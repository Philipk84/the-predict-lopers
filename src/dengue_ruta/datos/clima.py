"""Parte 2 · Clima: ERA5 e IDEAM -> gold.clima_semanal."""

from __future__ import annotations

import duckdb

from dengue_ruta import warehouse
from dengue_ruta.config import ANO_PRUEBA, ANOS_DESARROLLO, Paths
from dengue_ruta.extract import era5, ideam
from dengue_ruta.quality import Check, publish
from dengue_ruta.warehouse import count

DECISIONES = (
    "Semanas epidemiológicas de domingo a sábado.",
    "Lluvia: suma semanal en mm. Temperatura: promedio semanal en °C.",
    "ERA5 es el clima del modelo; IDEAM queda como complemento por sus huecos.",
    "IDEAM: lluvia fuera de 0-300 mm o temperatura fuera de 5-45 °C se marca y no se promedia.",
)


def run(paths: Paths, con: duckdb.DuckDBPyConnection) -> list[Check]:
    if not paths.era5.is_file():
        raise FileNotFoundError("Falta ERA5. Ejecute: dengue-ruta download era5 ideam")
    inputs = {
        "bronze.era5": warehouse.load_csv(con, "bronze.era5", paths.era5, era5.COLUMNS),
        "bronze.ideam": warehouse.load_csv(con, "bronze.ideam", paths.ideam, ideam.COLUMNS),
    }
    warehouse.run_sql(con, paths.sql, "clima")

    years = f"ano BETWEEN {ANOS_DESARROLLO[0]} AND {ANO_PRUEBA}"
    duplicadas = count(
        con, "SELECT count(*) - count(DISTINCT (ano, semana)) FROM gold.clima_semanal"
    )
    incompletas = count(
        con, f"SELECT count(*) FROM gold.clima_semanal WHERE {years} AND dias_clima < 7"
    )
    sin_ideam = count(
        con,
        f"SELECT count(*) FROM gold.clima_semanal WHERE {years} AND ideam_dias_precipitacion = 0",
    )
    dudosas = count(con, "SELECT count(*) FROM silver.ideam_diario WHERE dudosa")
    checks = [
        Check("Llave única año-semana", duplicadas == 0, f"{duplicadas} duplicadas"),
        Check("Siete días de clima ERA5", incompletas == 0, f"{incompletas} incompletas", False),
        Check("Cobertura IDEAM", sin_ideam == 0, f"{sin_ideam} semanas sin lluvia", False),
        Check("Lecturas IDEAM dudosas", dudosas == 0, f"{dudosas} estación-día", False),
    ]
    return publish(
        con,
        table="gold.clima_semanal",
        output=paths.gold / "clima_semanal.csv",
        report=paths.gold / "calidad_clima.md",
        inputs=inputs,
        checks=checks,
        decisions=DECISIONES,
        sections={
            "Cobertura por año (semanas)": "SELECT ano, count(*) AS semanas, "
            "count(*) FILTER (WHERE dias_clima = 7) AS era5_completo, "
            "count(*) FILTER (WHERE ideam_dias_precipitacion > 0) AS con_lluvia_ideam, "
            "count(*) FILTER (WHERE ideam_dias_temperatura > 0) AS con_temperatura_ideam "
            "FROM gold.clima_semanal GROUP BY ano ORDER BY ano",
            "Estaciones IDEAM": "SELECT variable, codigoestacion, count(*) AS dias, "
            "min(fecha) AS desde, max(fecha) AS hasta, round(avg(valor), 2) AS promedio_diario "
            "FROM silver.ideam_diario GROUP BY ALL ORDER BY variable, codigoestacion",
        },
    )
