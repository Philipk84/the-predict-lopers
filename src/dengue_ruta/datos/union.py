"""Une casos y clima -> gold.series_semanales (entrada del Modelo B)."""

from __future__ import annotations

import duckdb

from dengue_ruta import warehouse
from dengue_ruta.config import Paths
from dengue_ruta.quality import Check, publish
from dengue_ruta.warehouse import count


def run(paths: Paths, con: duckdb.DuckDBPyConnection) -> list[Check]:
    sources = {"bronze.oro_casos": "casos_semanales", "bronze.oro_clima": "clima_semanal"}
    inputs = {}
    for table, name in sources.items():
        path = paths.gold / f"{name}.csv"
        if not path.is_file():
            raise FileNotFoundError(f"Falta {path.name}. Ejecute antes: dengue-ruta run")
        inputs[table] = warehouse.load_csv(con, table, path, ())
    warehouse.run_sql(con, paths.sql, "union")

    total = count(con, "SELECT count(*) FROM gold.series_semanales")
    duplicadas = count(
        con,
        "SELECT count(*) - count(DISTINCT (cod_municipio, ano, semana)) FROM gold.series_semanales",
    )
    sin_clima = count(con, "SELECT count(*) FROM gold.series_semanales WHERE dias_clima < 7")
    checks = [
        Check(
            "Misma cantidad de semanas que casos",
            total == inputs["bronze.oro_casos"],
            f"{total} semanas",
        ),
        Check("Llave única municipio-año-semana", duplicadas == 0, f"{duplicadas} duplicadas"),
        Check("Clima completo en cada semana", sin_clima == 0, f"{sin_clima} incompletas", False),
    ]
    return publish(
        con,
        table="gold.series_semanales",
        output=paths.gold / "series_semanales.csv",
        report=paths.gold / "calidad_union.md",
        inputs=inputs,
        checks=checks,
        decisions=("Se conservan todas las semanas de casos; el clima se une por año y semana.",),
    )
