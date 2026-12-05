"""¿Mejora la alerta municipal con clima y población?

Compara el bosque aleatorio de la app (21 variables) contra el mismo modelo con clima,
con población y con ambos. Misma tabla, mismas filas y mismo protocolo que ``brote``.

Regla fijada antes de correr: una versión se adopta solo si con 2022 mejora la precisión
promedio en al menos 0,01. La prueba 2023-2024 se informa para todas, pero no decide.
No cambia el modelo ni los resultados que usa la app.

Uso: python -m dengue_ruta.models.experimento_clima
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as datos
from dengue_ruta.extract import nasa_power, poblacion
from dengue_ruta.models.brote import MODELOS, block_interval, evaluate, split
from dengue_ruta.models.common import markdown
from dengue_ruta.weeks import weeks_in_year

MODELO = "bosque"
MEJORA_MINIMA = 0.01
BLOQUES = ((0, "1_4"), (4, "5_8"), (8, "9_12"))  # semanas hacia atrás desde el aviso


def usual(values: np.ndarray, weeks: pd.DataFrame) -> np.ndarray:
    """Promedio de la misma semana en los 5 años anteriores (NaN si no hay 5)."""
    index = {key: i for i, key in enumerate(weeks.itertuples(index=False, name=None))}
    out = np.full(values.shape, np.nan)
    for (year, week), column in index.items():
        if year - datos.ANOS_CANAL < datos.PRIMER_ANO:
            continue
        previous = [
            index[(y, min(week, weeks_in_year(y)))]
            for y in range(year - datos.ANOS_CANAL, year)
        ]
        out[:, column] = values[:, previous].mean(axis=1)
    return out


def lag(values: np.ndarray, k: int) -> np.ndarray:
    out = np.full(values.shape, np.nan)
    out[:, k:] = values[:, : values.shape[1] - k]
    return out


def climate_features(series: datos.Series, raw: Path) -> dict[str, np.ndarray]:
    """Matrices municipio x semana; cada una usa solo semanas hasta la del aviso."""
    divipola = pd.read_csv(raw / "municipios" / "divipola.csv", dtype=str)
    place = nasa_power.cells(divipola).set_index("cod").loc[series.municipios["cod"]]
    climate = pd.read_csv(raw / "clima_nasa" / "clima_semanal_nasa.csv.gz")
    keys = list(zip(place["lat"].round(3), place["lon"].round(3), strict=True))
    climate["celda"] = list(zip(climate["lat"].round(3), climate["lon"].round(3), strict=True))
    columns = pd.MultiIndex.from_frame(series.semanas)
    out = {}
    for variable, name in (("lluvia_mm", "lluvia"), ("temperatura", "temperatura")):
        grid = climate.pivot_table(index="celda", columns=["ano", "semana"], values=variable)
        values = grid.reindex(columns=columns).loc[keys].to_numpy()
        four = datos.window_sum(values, 4) / (1 if name == "lluvia" else 4)
        for back, label in BLOQUES:
            out[f"{name}_{label}"] = lag(four, back) if back else four
        twelve = datos.window_sum(values, 12) / 12
        out[f"{name}_frente_a_lo_normal"] = twelve - usual(twelve, series.semanas)
    return out


def add_features(table: pd.DataFrame, series: datos.Series, raw: Path) -> dict[str, list[str]]:
    """Agrega las columnas nuevas a la tabla y devuelve las variables de cada versión."""
    base = table.attrs["variables"]
    muni = pd.Index(series.municipios["cod"]).get_indexer(table["cod"])
    week = table["t"].to_numpy()
    weather = climate_features(series, raw)
    for name, values in weather.items():
        table[name] = values[muni, week].astype("float32")

    people = poblacion.load(raw / "poblacion").pivot_table(
        index="cod", columns="ano", values="poblacion"
    )
    # municipios creados después: se usa el año más cercano que sí está
    people = people.reindex(columns=range(datos.PRIMER_ANO, datos.ULTIMO_ANO + 1))
    people = people.bfill(axis=1).ffill(axis=1)
    rows = people.index.get_indexer(table["cod"])
    if (rows < 0).any():
        raise ValueError(f"Sin población: {sorted(set(table['cod'][rows < 0]))}")
    size = people.to_numpy()[rows, table["ano"].to_numpy() - datos.PRIMER_ANO]
    table["poblacion"] = np.log(size).astype("float32")
    for name, cases in (
        ("incidencia_4s", table["casos_ultimas_4"].to_numpy()),
        ("incidencia_52s", np.expm1(table["casos_52s"].to_numpy())),
    ):
        table[name] = np.log1p(cases / size * 1e5).astype("float32")

    weather_names = list(weather)
    people_names = ["poblacion", "incidencia_4s", "incidencia_52s"]
    return {
        "actual": base,
        "con_clima": base + weather_names,
        "con_poblacion": base + people_names,
        "con_ambos": base + weather_names + people_names,
    }


def compare(table: pd.DataFrame, versions: dict, first: int, train_end: int, test: tuple):
    train = split(table, first, train_end)
    rows = split(table, *test)
    scores = {}
    for name, variables in versions.items():
        model = MODELOS[MODELO]().fit(train[variables], train["brote"])
        scores[name] = model.predict_proba(rows[variables])[:, 1]
        print(f"  {test[0]}-{test[1]} {name}", flush=True)
    results = [
        {"version": name, **{k: round(float(v), 3) for k, v in evaluate(rows, score).items()}}
        for name, score in scores.items()
    ]
    return rows, scores, results


def run(paths: Paths) -> dict:
    series, _ = datos.load(paths.raw)
    table = datos.build_table(series)
    versions = add_features(table, series, paths.raw)

    _, _, development = compare(table, versions, 2012, 2021, (2022, 2022))
    average = {row["version"]: row["precision_promedio"] for row in development}
    best = max(average, key=average.get)
    chosen = best if average[best] - average["actual"] >= MEJORA_MINIMA else "actual"

    rows, scores, test = compare(table, versions, 2012, 2022, (2023, 2024))
    summary = {
        "modelo": MODELO,
        "regla": f"adoptar solo si en 2022 mejora la precisión promedio >= {MEJORA_MINIMA}",
        "elegida": chosen,
        "variables_nuevas": versions["con_ambos"][len(versions["actual"]) :],
        "desarrollo_2022": development,
        "prueba_2023_2024": test,
        "ic95_diferencia_precision_promedio": {
            name: block_interval(rows, scores[name], scores["actual"])
            for name in versions
            if name != "actual"
        },
    }
    out = paths.gold / "experimento"
    out.mkdir(parents=True, exist_ok=True)
    (out / "clima_poblacion.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    report = [
        "# Experimento: clima y población en la alerta municipal",
        "",
        "Generado por `python -m dengue_ruta.models.experimento_clima`.",
        "",
        f"- Regla: {summary['regla']}. Resultado: **{chosen}**.",
        "- Clima: NASA POWER por celda de unos 55 x 70 km. Población: proyecciones del DANE.",
        "",
        "## Desarrollo (2022)",
        "",
        *markdown(development),
        "",
        "## Prueba (2023-2024)",
        "",
        *markdown(test),
        "",
        "## Diferencia de precisión promedio frente a la actual (IC 95 %, 2023-2024)",
        "",
        *markdown(
            [
                {"version": name, "todos": str(v["todos"]), "brotes_nuevos": str(v["nuevos"])}
                for name, v in summary["ic95_diferencia_precision_promedio"].items()
            ]
        ),
    ]
    (out / "informe_experimento.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    run(Paths())
    print((Paths().gold / "experimento" / "informe_experimento.md").read_text(encoding="utf-8"))
