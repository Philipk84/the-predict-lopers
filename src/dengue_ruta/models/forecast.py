"""Modelo B: casos de dengue notificados en Cali la semana siguiente.

Se compara repetir el último conteo, Poisson con historial y Poisson con historial y clima.
El modelo se elige validando en 2023 (entrenando con 2022). 2024 solo se usa para evaluar.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from dengue_ruta.config import ANO_PRUEBA, ANOS_DESARROLLO

HISTORIA = ["lag0", "lag1", "lag2", "lag3", "sin_semana", "cos_semana"]
CLIMA = ["lluvia_0_3", "lluvia_4_7", "temp_0_3", "temp_4_7"]
FEATURES = {"poisson_historia": HISTORIA, "poisson_clima": HISTORIA + CLIMA}
PERSISTENCIA = "persistencia"


def build_features(series: pd.DataFrame) -> pd.DataFrame:
    """Cada fila usa datos hasta la semana t para predecir la semana t+1."""
    data = series.sort_values(["ano", "semana"]).reset_index(drop=True)
    out = pd.DataFrame(
        {
            "ano": data["ano"].shift(-1),
            "semana": data["semana"].shift(-1),
            "observado": data["conteo"].shift(-1),
            PERSISTENCIA: data["conteo"],
        }
    )
    for lag in range(4):
        out[f"lag{lag}"] = np.log1p(data["conteo"].shift(lag))
    angle = 2 * np.pi * out["semana"] / 52
    out["sin_semana"], out["cos_semana"] = np.sin(angle), np.cos(angle)
    for name, column in (("lluvia", "precipitacion_mm"), ("temp", "temperatura_media")):
        window = data[column].astype(float).rolling(4).mean()
        out[f"{name}_0_3"], out[f"{name}_4_7"] = window, window.shift(4)
    return out.dropna(subset=["observado", "lag3"]).reset_index(drop=True)


def _predict(train: pd.DataFrame, test: pd.DataFrame, columns: list[str]) -> np.ndarray:
    model = make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.1, max_iter=1000))
    model.fit(train[columns], train["observado"])
    return model.predict(test[columns])


def metrics(observed: pd.Series, predicted: pd.Series, threshold: float) -> dict[str, float]:
    high, alert = observed > threshold, predicted > threshold
    return {
        "mae": round(float(np.mean(np.abs(observed - predicted))), 1),
        "semanas_altas": int(high.sum()),
        "detectadas": int((high & alert).sum()),
        "omitidas": int((high & ~alert).sum()),
        "falsas_alertas": int((~high & alert).sum()),
    }


def evaluate(series: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    data = build_features(series)
    candidates = [PERSISTENCIA, "poisson_historia"]
    if not data[CLIMA].dropna().empty:
        candidates.append("poisson_clima")
        data = data.dropna(subset=CLIMA)  # mismos casos para todas las alternativas

    first, last = ANOS_DESARROLLO
    development = data[data["ano"].isin(ANOS_DESARROLLO)]
    train = development[development["ano"] == first]
    validation = development[development["ano"] == last].copy()
    test = data[data["ano"] == ANO_PRUEBA].copy()
    if train.empty or validation.empty or test.empty:
        raise ValueError("Faltan semanas de desarrollo o de prueba para evaluar.")

    history = series[series["ano"].isin(ANOS_DESARROLLO)]
    threshold = float(history["conteo"].quantile(0.75))

    validation_mae = {}
    for name in candidates:
        if name != PERSISTENCIA:
            validation[name] = _predict(train, validation, FEATURES[name])
            test[name] = _predict(development, test, FEATURES[name])
        validation_mae[name] = metrics(validation["observado"], validation[name], threshold)["mae"]
    selected = min(validation_mae, key=validation_mae.get)

    summary = {
        "umbral": threshold,
        "criterio_umbral": "percentil 75 de los conteos de desarrollo",
        "modelo_seleccionado": selected,
        "mae_validacion_2023": validation_mae,
        "prueba_2024": {n: metrics(test["observado"], test[n], threshold) for n in candidates},
    }
    result = test[["ano", "semana", "observado", *candidates]].copy()
    result[["ano", "semana"]] = result[["ano", "semana"]].astype(int)
    result["estimado"] = result[selected]
    result["umbral"] = threshold
    result["aviso"] = result["estimado"] > threshold
    return result.round(1), summary


def run(gold: Path) -> dict:
    result, summary = evaluate(pd.read_csv(gold / "series_semanales.csv"))
    result.to_csv(gold / "pronosticos.csv", index=False)
    (gold / "metricas_pronostico.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return summary
