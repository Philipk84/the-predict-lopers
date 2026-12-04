"""Parte 1 · Casos: SIVIGILA -> gold.casos_semanales."""

from __future__ import annotations

import duckdb

from dengue_ruta import warehouse
from dengue_ruta.config import Paths
from dengue_ruta.extract import sivigila
from dengue_ruta.quality import Check, publish
from dengue_ruta.warehouse import count

DECISIONES = (
    "Solo evento 210 (dengue) del municipio 76001.",
    "Los códigos se limpian y completan a cinco dígitos.",
    "Si hay varias filas de una semana, se suman y se reporta el aviso.",
)


def run(paths: Paths, con: duckdb.DuckDBPyConnection) -> list[Check]:
    if not paths.sivigila.is_file():
        raise FileNotFoundError("Falta SIVIGILA. Ejecute: dengue-ruta download sivigila")
    rows = warehouse.load_csv(con, "bronze.sivigila", paths.sivigila, sivigila.COLUMNS)
    warehouse.run_sql(con, paths.sql, "casos")

    total = count(con, "SELECT count(*) FROM gold.casos_semanales")
    repetidas = count(
        con, "SELECT count(*) - count(DISTINCT (cod_mun_o, ano, semana)) FROM bronze.sivigila"
    )
    negativos = count(con, "SELECT count(*) FROM gold.casos_semanales WHERE conteo < 0")
    huecos = count(
        con,
        """
        SELECT count(*) FROM (
            SELECT datediff('day', lag(fecha_inicio) OVER (
                PARTITION BY cod_municipio ORDER BY fecha_inicio), fecha_inicio) AS salto
            FROM gold.casos_semanales
        ) WHERE salto <> 7
        """,
    )
    checks = [
        Check("Serie con datos", total > 0, f"{total} semanas"),
        Check("Conteos no negativos", negativos == 0, f"{negativos} negativos"),
        Check("Semanas consecutivas", huecos == 0, f"{huecos} saltos"),
        Check("Filas repetidas en la fuente", repetidas == 0, str(repetidas), False),
    ]
    return publish(
        con,
        table="gold.casos_semanales",
        output=paths.gold / "casos_semanales.csv",
        report=paths.gold / "calidad_casos.md",
        inputs={"bronze.sivigila": rows},
        checks=checks,
        decisions=DECISIONES,
        sections={
            "Casos por año": "SELECT ano, count(*) AS semanas, sum(conteo) AS casos, "
            "max(conteo) AS maximo_semanal FROM gold.casos_semanales GROUP BY ano ORDER BY ano"
        },
    )
