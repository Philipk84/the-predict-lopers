"""Probabilidad de brote de dengue por municipio en las próximas 4 semanas.

Protocolo (fijado antes de mirar la prueba):
- Referencias simples: "sigue en brote" y "ya está cerca del límite".
- Desarrollo: entrenar 2012-2021 y elegir con 2022 (precisión promedio).
- Elección: el más simple a menos de 0,01 del mejor.
- Prueba: 2023-2024, reentrenando con 2012-2022. No se usa para elegir.
- Prueba extra: 2025, con ese mismo modelo y sin cambiar nada.

Uso: python -m dengue_ruta.models.brote
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as datos
from dengue_ruta.models.common import markdown, simplest_within

#: puntaje de cada referencia simple (mayor = más riesgo)
SIMPLES = {"sigue_en_brote": "distancia_actual", "cerca_del_limite": "distancia_proximo"}
MODELOS = {
    "logistica": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
    "bosque": lambda: RandomForestClassifier(
        n_estimators=200, min_samples_leaf=50, max_samples=0.5, n_jobs=-1, random_state=0
    ),
    "boosting": lambda: HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=300, max_leaf_nodes=15, min_samples_leaf=200, random_state=0
    ),
}
ORDEN = (*SIMPLES, *MODELOS)
TOLERANCIA = 0.01
TOP = 50
BLOQUE = 8  # semanas por bloque en el remuestreo
REMUESTREOS = 500


def split(table: pd.DataFrame, first: int, last: int) -> pd.DataFrame:
    """Filas cuyo origen y ventana objetivo caen dentro de ``first``..``last``."""
    return table[(table["ano"] >= first) & (table["ano_fin"] <= last)]


def predict(train: pd.DataFrame, test: pd.DataFrame, variables: list[str]) -> dict:
    scores = {name: test[column].to_numpy() for name, column in SIMPLES.items()}
    for name, make in MODELOS.items():
        model = make().fit(train[variables], train["brote"])
        scores[name] = model.predict_proba(test[variables])[:, 1]
    return scores


def top_flags(weeks: np.ndarray, score: np.ndarray, sizes: dict) -> np.ndarray:
    """Marca, en cada semana, los ``sizes[semana]`` municipios con mayor puntaje."""
    order = np.lexsort((-score, weeks))
    rank = pd.Series(weeks[order]).groupby(weeks[order]).cumcount().to_numpy()
    flags = np.zeros(len(score), dtype=bool)
    flags[order] = rank < pd.Series(weeks[order]).map(sizes).to_numpy()
    return flags


def evaluate(test: pd.DataFrame, score: np.ndarray) -> dict:
    y = test["brote"].to_numpy().astype(bool)
    weeks = test["t"].to_numpy()
    new = test["en_brote_hoy"].to_numpy() == 0
    top = top_flags(weeks, score, dict.fromkeys(np.unique(weeks), TOP))
    # mismo número de avisos por semana que la regla "sigue en brote"
    alerts = test.groupby("t")["en_brote_hoy"].sum().to_dict()
    same = top_flags(weeks, score, alerts)
    new_top = top_flags(weeks[new], score[new], dict.fromkeys(np.unique(weeks), TOP))
    return {
        "precision_promedio": average_precision_score(y, score),
        "auc": roc_auc_score(y, score),
        f"aciertos_top{TOP}": y[top].mean(),
        "aciertos_avisos": y[same].mean(),
        "brotes_detectados": y[same].sum() / y.sum(),
        "nuevos_precision_promedio": average_precision_score(y[new], score[new]),
        f"nuevos_aciertos_top{TOP}": y[new][new_top].mean(),
    }


def block_interval(test: pd.DataFrame, chosen: np.ndarray, other: np.ndarray) -> dict:
    """IC 95 % de la diferencia (elegido - referencia), remuestreando bloques de semanas."""
    y = test["brote"].to_numpy()
    new = test["en_brote_hoy"].to_numpy() == 0
    weeks = test["t"].to_numpy()
    unique = np.unique(weeks)
    blocks = [np.flatnonzero(np.isin(weeks, unique[i : i + BLOQUE]))
              for i in range(0, len(unique), BLOQUE)]
    rng = np.random.default_rng(0)
    total, fresh = [], []
    for _ in range(REMUESTREOS):
        rows = np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))])
        total.append(average_precision_score(y[rows], chosen[rows])
                     - average_precision_score(y[rows], other[rows]))
        rows = rows[new[rows]]
        fresh.append(average_precision_score(y[rows], chosen[rows])
                     - average_precision_score(y[rows], other[rows]))
    return {
        name: [round(float(v), 3) for v in np.percentile(values, [2.5, 97.5])]
        for name, values in (("todos", total), ("nuevos", fresh))
    }


def calibration(y: np.ndarray, probability: np.ndarray) -> list[dict]:
    bins = np.digitize(probability, [0.1, 0.25, 0.5, 0.75])
    labels = ["0-10 %", "10-25 %", "25-50 %", "50-75 %", "75-100 %"]
    return [
        {
            "probabilidad_dada": label,
            "casos": int((bins == i).sum()),
            "promedio_dado": round(float(probability[bins == i].mean()), 2),
            "brotes_reales": round(float(y[bins == i].mean()), 2),
        }
        for i, label in enumerate(labels)
        if (bins == i).any()
    ]


def rounded(rows: dict) -> list[dict]:
    return [
        {"modelo": name, **{k: round(float(v), 3) for k, v in values.items()}}
        for name, values in rows.items()
    ]


def run(paths: Paths) -> dict:
    series, quality = datos.load(paths.raw, datos.ANO_MAPA)
    table = datos.build_table(series)
    variables = table.attrs["variables"]

    train, validation = split(table, 2012, 2021), split(table, 2022, 2022)
    development = {
        name: evaluate(validation, score)
        for name, score in predict(train, validation, variables).items()
    }
    chosen = simplest_within(
        {name: v["precision_promedio"] for name, v in development.items()},
        ORDEN,
        tolerance=TOLERANCIA,
        higher_is_better=True,
    )

    train = split(table, 2012, 2022)
    mapa = split(table, 2023, datos.ANO_MAPA)  # semanas que muestran las páginas
    todos = predict(train, mapa, variables)
    en_prueba = (mapa["ano_fin"] <= 2024).to_numpy()
    en_extra = (mapa["ano"] == datos.ANO_MAPA).to_numpy()
    test, extra = mapa[en_prueba], mapa[en_extra]
    scores = {name: score[en_prueba] for name, score in todos.items()}
    results_extra = {name: evaluate(extra, score[en_extra]) for name, score in todos.items()}
    results = {name: evaluate(test, score) for name, score in scores.items()}
    by_year = {
        year: {
            name: evaluate(test[test["ano"] == year], score[test["ano"].to_numpy() == year])
            for name, score in scores.items()
        }
        for year in (2023, 2024)
    }
    intervals = {
        reference: block_interval(test, scores[chosen], scores[reference])
        for reference in SIMPLES
        if reference != chosen
    }
    y = test["brote"].to_numpy()
    reliability, brier = [], None
    if chosen in MODELOS:
        reliability = calibration(y, scores[chosen])
        brier = {
            "modelo": round(float(brier_score_loss(y, scores[chosen])), 4),
            "frecuencia_historica": round(
                float(brier_score_loss(y, np.full(len(y), train["brote"].mean()))), 4
            ),
        }

    summary = {
        "calidad": quality,
        "filas": {"entrenamiento": len(train), "prueba": len(test)},
        "municipios_evaluados": int(test["cod"].nunique()),
        "frecuencia_brote_prueba": round(float(y.mean()), 3),
        "brotes_nuevos_frecuencia": round(float(y[test["en_brote_hoy"] == 0].mean()), 3),
        "elegido": chosen,
        "desarrollo_2022": rounded(development),
        "prueba_2023_2024": rounded(results),
        "prueba_2025": rounded(results_extra),
        "frecuencia_brote_2025": round(float(extra["brote"].mean()), 3),
        "por_ano": {year: rounded(values) for year, values in by_year.items()},
        "ic95_diferencia_precision_promedio": intervals,
        "calibracion": reliability,
        "brier": brier,
    }

    out = paths.gold / "brote"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metricas_brote.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    columns = ["cod", "ano", "semana", "casos_ultimas_4", "limite", "en_brote_hoy",
               "casos_proximas_4", "brote"]
    probabilities = mapa[[*columns, "ano_fin"]].copy()
    probabilities["probabilidad"] = np.round(todos[chosen], 3)
    probabilities.merge(series.municipios, on="cod").to_csv(
        out / "probabilidades_brote.csv", index=False
    )
    table[["cod", "ano", "semana", *columns[3:]]].to_csv(
        out / "municipio_semana.csv.gz", index=False
    )

    report = [
        "# Brote de dengue por municipio, próximas 4 semanas",
        "",
        "Generado por `python -m dengue_ruta.models.brote`.",
        "",
        f"- Elegido con 2022: **{chosen}**.",
        f"- Prueba 2023-2024: {len(test)} filas, {summary['municipios_evaluados']} municipios, "
        f"brote en {summary['frecuencia_brote_prueba']:.0%}.",
        "",
        "## Datos y decisiones",
        "",
        *(f"- {line}" for line in datos.DECISIONES),
        "",
        *markdown([{"chequeo": k, "valor": v} for k, v in quality.items()]),
        "",
        "## Desarrollo (2022)",
        "",
        *markdown(summary["desarrollo_2022"]),
        "",
        "## Prueba (2023-2024)",
        "",
        f"`aciertos_top{TOP}`: de los {TOP} municipios marcados cada semana, fracción que tuvo "
        "brote. `aciertos_avisos` y `brotes_detectados` usan tantos avisos como la regla "
        "`sigue_en_brote`. `nuevos_*`: solo municipios que no estaban en brote.",
        "",
        *markdown(summary["prueba_2023_2024"]),
    ]
    report += [
        "",
        "## Prueba extra: 2025 (mismo modelo, año que no se usó para nada)",
        "",
        f"Brote en {summary['frecuencia_brote_2025']:.0%} de las filas.",
        "",
        *markdown(summary["prueba_2025"]),
    ]
    for year, rows in summary["por_ano"].items():
        report += ["", f"## Prueba {year}", "", *markdown(rows)]
    report += ["", "## Diferencia de precisión promedio del elegido (IC 95 %)", ""]
    report += [f"- Frente a {name}: {value}" for name, value in intervals.items()]
    if reliability:
        report += ["", "## ¿La probabilidad es creíble?", "", *markdown(reliability), "",
                   f"Brier (menos es mejor): {brier}."]
    (out / "informe_brote.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    result = run(Paths())
    print(json.dumps(result, indent=1, ensure_ascii=False))
