"""Modelo B: casos de dengue notificados en Cali las próximas semanas.

Protocolo (fijado antes de mirar la prueba):
- Referencia simple: repetir el último conteo (persistencia).
- Validación: 2023, semana a semana, reentrenando solo con lo ya observado.
- Elección: el modelo más simple cuyo MAE de 2023 esté a menos de 5 % del mejor.
- Prueba: 2024, con el mismo procedimiento. No se usa para elegir.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import PoissonRegressor, RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from dengue_ruta.config import ANO_PRUEBA, ANOS_DESARROLLO
from dengue_ruta.models.common import markdown, simplest_within

ESTACION = ["sin_semana", "cos_semana"]
NIVELES = ["lag0", "lag1", "lag2", "lag3", *ESTACION]
CAMBIOS = ["lag0", "cambio0", "cambio1", "cambio2", *ESTACION]
CLIMA = ["lluvia_0_3", "lluvia_4_7", "temp_0_3", "temp_4_7"]

PERSISTENCIA = "persistencia"
#: Referencias sin entrenamiento.
SIMPLES = (PERSISTENCIA, "media_movil_4")
#: nombre -> (tipo, variables). "cambio" predice cuánto sube o baja respecto a hoy.
MODELOS = {
    "ridge_cambio": ("cambio_ridge", CAMBIOS),
    "ridge_cambio_clima": ("cambio_ridge", CAMBIOS + CLIMA),
    "poisson_niveles": ("nivel_poisson", NIVELES),
    "poisson_niveles_clima": ("nivel_poisson", NIVELES + CLIMA),
    "bosque_cambio_clima": ("cambio_bosque", CAMBIOS + CLIMA),
}
ORDEN = (*SIMPLES, *MODELOS)  # del más simple al más complejo
TOLERANCIA = 0.05
HORIZONTES = (1, 2, 3, 4)


def build_features(series: pd.DataFrame, horizon: int = 1) -> pd.DataFrame:
    """Cada fila usa datos hasta la semana ``origen`` para predecir ``origen + horizon``."""
    data = series.sort_values(["ano", "semana"]).reset_index(drop=True)
    counts = data["conteo"].astype(float)
    logs = np.log1p(counts)
    out = pd.DataFrame(
        {
            "origen": data.index,
            "ano": data["ano"].shift(-horizon),
            "semana": data["semana"].shift(-horizon),
            "observado": counts.shift(-horizon),
            PERSISTENCIA: counts,
            "media_movil_4": counts.rolling(4).mean(),
        }
    )
    for lag in range(4):
        out[f"lag{lag}"] = logs.shift(lag)
    for lag in range(3):
        out[f"cambio{lag}"] = logs.shift(lag) - logs.shift(lag + 1)
    angle = 2 * np.pi * out["semana"] / 52
    out["sin_semana"], out["cos_semana"] = np.sin(angle), np.cos(angle)
    for name, column in (("lluvia", "precipitacion_mm"), ("temp", "temperatura_media")):
        window = data[column].astype(float).rolling(4).mean()
        out[f"{name}_0_3"], out[f"{name}_4_7"] = window, window.shift(4)
    # Todas las alternativas se evalúan en las mismas semanas.
    return out.dropna().reset_index(drop=True)


def _fit_predict(kind: str, train: pd.DataFrame, row: pd.DataFrame, columns: list[str]) -> float:
    if kind == "nivel_poisson":
        model = make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.1, max_iter=1000))
        model.fit(train[columns], train["observado"])
        return float(model.predict(row[columns])[0])
    target = np.log1p(train["observado"]) - train["lag0"]
    if kind == "cambio_ridge":
        model = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-1, 3, 9)))
    else:
        model = RandomForestRegressor(n_estimators=200, min_samples_leaf=5, random_state=0)
    model.fit(train[columns], target)
    change = float(model.predict(row[columns])[0])
    return float(max(np.expm1(row["lag0"].iloc[0] + change), 0.0))


def walk_forward(data: pd.DataFrame, year: int, horizon: int = 1) -> pd.DataFrame:
    """Pronostica cada semana de ``year`` entrenando solo con resultados ya conocidos."""
    result = data[data["ano"] == year].copy()
    predictions: dict[str, list[float]] = {name: [] for name in MODELOS}
    for position in range(len(result)):
        row = result.iloc[[position]]
        train = data[data["origen"] <= row["origen"].iloc[0] - horizon]
        for name, (kind, columns) in MODELOS.items():
            predictions[name].append(_fit_predict(kind, train, row, columns))
    for name, values in predictions.items():
        result[name] = values
    return result


def metrics(observed: pd.Series, predicted: pd.Series, threshold: float) -> dict[str, float]:
    error = np.abs(observed - predicted)
    high, alert = observed > threshold, predicted > threshold
    return {
        "mae": round(float(error.mean()), 1),
        "rmse": round(float(np.sqrt(np.mean(error**2))), 1),
        "semanas_altas": int(high.sum()),
        "detectadas": int((high & alert).sum()),
        "omitidas": int((high & ~alert).sum()),
        "falsas_alertas": int((~high & alert).sum()),
    }


def difference_interval(
    observed: np.ndarray, model: np.ndarray, baseline: np.ndarray, *, block: int = 4
) -> tuple[float, float]:
    """IC 95 % de MAE(modelo) - MAE(referencia), remuestreando bloques de semanas."""
    difference = np.abs(observed - model) - np.abs(observed - baseline)
    n = len(difference)
    rng = np.random.default_rng(0)
    starts = rng.integers(0, n - block + 1, size=(5000, int(np.ceil(n / block))))
    index = (starts[:, :, None] + np.arange(block)).reshape(len(starts), -1)[:, :n]
    low, high = np.percentile(difference[index].mean(axis=1), [2.5, 97.5])
    return round(float(low), 1), round(float(high), 1)


def error_by_phase(test: pd.DataFrame) -> list[dict[str, object]]:
    """MAE según la semana pronosticada subió, bajó o se mantuvo (±10 %)."""
    ratio = test["observado"] / test[PERSISTENCIA]
    phases = {"sube más de 10 %": ratio > 1.1, "estable": ratio.between(0.9, 1.1),
              "baja más de 10 %": ratio < 0.9}
    return [
        {"fase": phase, "semanas": int(mask.sum()),
         **{name: round(float(np.abs(test.loc[mask, "observado"] - test.loc[mask, name]).mean()), 1)
            for name in ORDEN}}
        for phase, mask in phases.items()
        if mask.any()
    ]


def evaluate_horizon(series: pd.DataFrame, horizon: int) -> dict:
    data = build_features(series, horizon)
    validation_year, test_year = ANOS_DESARROLLO[-1], ANO_PRUEBA
    validation = walk_forward(data, validation_year, horizon)
    test = walk_forward(data, test_year, horizon)
    if validation.empty or test.empty:
        raise ValueError("Faltan semanas de validación o de prueba para evaluar.")
    scores = {
        name: float(np.abs(validation["observado"] - validation[name]).mean()) for name in ORDEN
    }
    selected = simplest_within(
        scores, ORDEN, tolerance=TOLERANCIA * min(scores.values()), higher_is_better=False
    )
    return {"validation_mae": scores, "selected": selected, "validation": validation, "test": test}


def evaluate(series: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    history = series[series["ano"].isin(ANOS_DESARROLLO)]
    threshold = float(history["conteo"].quantile(0.75))
    results = {horizon: evaluate_horizon(series, horizon) for horizon in HORIZONTES}
    main = results[1]
    test, selected = main["test"], main["selected"]
    observed = test["observado"].to_numpy()
    baseline = test[PERSISTENCIA].to_numpy()

    test_metrics = {}
    for name in ORDEN:
        values = metrics(test["observado"], test[name], threshold)
        values["mae_vs_persistencia_%"] = round(
            100 * (values["mae"] / np.abs(observed - baseline).mean() - 1), 1
        )
        low, high = difference_interval(observed, test[name].to_numpy(), baseline)
        values["ic95_diferencia"] = f"{low} a {high}"
        test_metrics[name] = values

    summary = {
        "umbral": threshold,
        "criterio_umbral": "percentil 75 de los conteos de desarrollo",
        "criterio_seleccion": "el modelo más simple a menos de 5 % del mejor MAE de 2023",
        "modelo_seleccionado": selected,
        "mae_validacion_2023": {n: round(v, 1) for n, v in main["validation_mae"].items()},
        "prueba_2024": test_metrics,
        "error_por_fase_2023": error_by_phase(main["validation"]),
        "error_por_fase_2024": error_by_phase(test),
        "horizontes": {
            str(h): {
                "elegido_en_2023": r["selected"],
                "mae_2023": {n: round(v, 1) for n, v in r["validation_mae"].items()},
                "mae_2024": {
                    n: metrics(r["test"]["observado"], r["test"][n], threshold)["mae"]
                    for n in ORDEN
                },
            }
            for h, r in results.items()
        },
    }
    table = test[["ano", "semana", "observado", *ORDEN]].copy()
    table[["ano", "semana"]] = table[["ano", "semana"]].astype(int)
    table["estimado"] = table[selected]
    table["umbral"] = threshold
    table["aviso"] = table["estimado"] > threshold
    return table.round(1), summary


def report(table: pd.DataFrame, summary: dict) -> str:
    selected = summary["modelo_seleccionado"]
    lines = ["# Modelo B: pronóstico semanal", "", "Generado por `dengue-ruta forecast`.", ""]
    lines += [f"- Elección: {summary['criterio_seleccion']}.", f"- Elegido: **{selected}**.",
              f"- Umbral de aviso: {summary['umbral']} casos.", ""]
    lines += ["## Una semana adelante", ""]
    lines += markdown([
        {"modelo": n, "MAE 2023 (elección)": summary["mae_validacion_2023"][n],
         "MAE 2024": v["mae"], "vs persistencia %": v["mae_vs_persistencia_%"],
         "IC95 diferencia": v["ic95_diferencia"], "RMSE": v["rmse"],
         "altas detectadas": f"{v['detectadas']}/{v['semanas_altas']}",
         "falsas alertas": v["falsas_alertas"]}
        for n, v in summary["prueba_2024"].items()
    ])
    for year in ("2023", "2024"):
        lines += ["", f"## Dónde falla cada uno (MAE {year} por fase)", ""]
        lines += markdown(summary[f"error_por_fase_{year}"])
    lines += ["", "## Más semanas de anticipación (MAE en 2024)", ""]
    lines += markdown([
        {"semanas adelante": h, "elegido en 2023": v["elegido_en_2023"], **v["mae_2024"]}
        for h, v in summary["horizontes"].items()
    ])
    worst = table.assign(error=(table["observado"] - table["estimado"]).abs()).nlargest(5, "error")
    lines += ["", f"## Cinco peores semanas de {selected}", ""]
    lines += markdown([
        {"año": int(r.ano), "semana": int(r.semana), "observado": int(r.observado),
         "estimado": int(round(r.estimado)), "error": int(round(r.error))}
        for r in worst.itertuples()
    ])
    return "\n".join([*lines, ""])


def run(gold: Path) -> dict:
    table, summary = evaluate(pd.read_csv(gold / "series_semanales.csv"))
    table.to_csv(gold / "pronosticos.csv", index=False)
    (gold / "metricas_pronostico.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (gold / "informe_pronostico.md").write_text(report(table, summary), encoding="utf-8")
    return summary
