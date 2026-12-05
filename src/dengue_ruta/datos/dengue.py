"""Dataset único para el clasificador dengue sí/no: cohorte de Malasia + SINAN de Brasil.

Se apilan las dos fuentes usando solo las variables que ambas tienen y que una persona puede
contestar en una encuesta en línea. No se cruzan personas: cada fila es una persona de una
de las dos fuentes.

Requiere data/gold/clinica/casos_clinicos.csv (``dengue-ruta run clinica``) y el archivo de
Brasil en data/raw/brasil/ (no está en git por tamaño; ver docs/fuentes.md).
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from dengue_ruta import warehouse
from dengue_ruta.config import Paths
from dengue_ruta.quality import Check, publish
from dengue_ruta.warehouse import count

#: Las variables comunes a las dos fuentes.
FEATURES = (
    "edad",
    "mujer",
    "dias_sintomas",
    "fiebre",
    "dolor_cabeza",
    "dolor_ojos",
    "dolor_muscular",
    "nauseas",
    "vomito",
    "erupcion",
    "diabetes",
    "hipertension",
)
ETIQUETA = "dengue"
TOTAL = 5000

#: Columnas que se leen de Brasil: nada que identifique a una persona o a un centro.
COLUMNAS_BRASIL = (
    "DT_NOTIFIC", "DT_SIN_PRI", "SG_UF_NOT", "NU_IDADE_N", "CS_SEXO", "FEBRE", "MIALGIA",
    "CEFALEIA", "EXANTEMA", "VOMITO", "NAUSEA", "ARTRALGIA", "DOR_RETRO", "DIABETES",
    "HIPERTENSA", "CLASSI_FIN", "RESUL_NS1", "RESUL_PCR_", "RESUL_SORO", "RESUL_VI_N",
    "DT_NS1", "DT_PCR",
)

DECISIONES = (
    "Cada fila es una persona; las dos fuentes se apilan, no se cruzan personas.",
    "Solo adultos y solo variables presentes en ambas fuentes y contestables en una encuesta.",
    "Se excluyen temperatura, tos, dolor de garganta, diarrea y similares: Brasil no las tiene.",
    "Dolor abdominal y sangrado se excluyen: Brasil solo los registra en casos con alarma.",
    "Brasil no trae descartados: negativo = prueba PCR o NS1 negativa en los días 0 a 5.",
    "NS1 negativa no descarta dengue del todo: algunos negativos pueden ser dengue.",
    "Positivos de Brasil tomados del mismo estado y mes que los negativos.",
    "La cohorte de Malasia incluyó solo personas con fiebre: fiebre = 1 para todas.",
    "origen y confirmacion sirven para evaluar; el modelo no los usa.",
)


def ruta_brasil(paths: Paths) -> Path:
    return paths.raw / "brasil" / "DENGBR26.csv"


def salida(gold: Path) -> Path:
    return gold / "clinica" / "casos_dengue.csv"


def run(paths: Paths, con: duckdb.DuckDBPyConnection, *, total: int = TOTAL) -> list[Check]:
    brasil, cohorte = ruta_brasil(paths), paths.gold / "clinica" / "casos_clinicos.csv"
    if not brasil.is_file():
        raise FileNotFoundError(f"Falta {brasil}. Ver docs/fuentes.md.")
    if not cohorte.is_file():
        raise FileNotFoundError("Falta la cohorte limpia. Ejecute: dengue-ruta run clinica")

    for schema in ("bronze", "silver", "gold"):
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    columns = ", ".join(COLUMNAS_BRASIL)
    con.execute(
        f"CREATE OR REPLACE TABLE bronze.brasil AS SELECT row_number() OVER () AS fila, "
        f"{columns} FROM read_csv(?, all_varchar = true, header = true)",
        [str(brasil)],
    )
    con.execute(
        "CREATE OR REPLACE TABLE silver.cohorte AS SELECT *, "
        "CASE sexo WHEN 'F' THEN 1 WHEN 'M' THEN 0 END AS mujer FROM read_csv(?)",
        [str(cohorte)],
    )
    features = ", ".join(FEATURES)
    complete = " AND ".join(f"{name} IS NOT NULL" for name in FEATURES if name != "fiebre")
    con.execute(
        f"CREATE OR REPLACE TABLE silver.cohorte_completa AS "
        f"SELECT * FROM (SELECT *, 1 AS fiebre FROM silver.cohorte) WHERE {complete}"
    )
    de_malasia = count(con, "SELECT count(*) FROM silver.cohorte_completa")
    con.execute(
        "CREATE OR REPLACE TEMP TABLE _objetivo AS SELECT CAST(? AS BIGINT) AS negativos",
        [(total - de_malasia) // 2],
    )
    warehouse.run_sql(con, paths.sql, "brasil")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.casos_dengue AS
        SELECT 'malasia' AS origen, 'cohorte' AS confirmacion, dengue, {features}
        FROM (SELECT * FROM silver.cohorte_completa ORDER BY id)
        UNION ALL
        SELECT 'brasil', confirmacion, CAST(confirmacion LIKE '%positiva' AS INTEGER),
               edad, CAST(sexo = 'F' AS INTEGER), CAST(dias_sintomas AS INTEGER),
               {", ".join(FEATURES[3:])}
        FROM (
            SELECT * FROM silver.brasil_negativos
            UNION ALL BY NAME SELECT * FROM silver.brasil_positivos
            ORDER BY orden
        )
        """
    )

    filas = count(con, "SELECT count(*) FROM gold.casos_dengue")
    vacios = count(
        con,
        "SELECT count(*) FROM gold.casos_dengue WHERE "
        + " OR ".join(f"{name} IS NULL" for name in FEATURES),
    )
    negativos = count(con, "SELECT count(*) FROM silver.brasil_negativos")
    positivos = count(con, "SELECT count(*) FROM silver.brasil_positivos")
    checks = [
        Check("Tamaño pedido", abs(filas - total) <= total * 0.02, f"{filas} de {total}", False),
        Check("Sin vacíos", vacios == 0, f"{vacios} filas con vacíos"),
        Check("Brasil con ambas clases", min(negativos, positivos) > 0,
              f"{positivos} positivos y {negativos} negativos"),
        Check("Positivos emparejados", positivos == negativos,
              f"faltan {negativos - positivos}", False),
    ]
    return publish(
        con,
        table="gold.casos_dengue",
        output=salida(paths.gold),
        report=paths.gold / "calidad_dengue.md",
        inputs={"bronze.brasil": count(con, "SELECT count(*) FROM bronze.brasil"),
                "silver.cohorte_completa": de_malasia},
        checks=checks,
        decisions=DECISIONES,
        sections={
            "Origen y tipo de prueba": "SELECT origen, confirmacion, dengue, count(*) AS personas "
            "FROM gold.casos_dengue GROUP BY ALL ORDER BY ALL",
            "Porcentaje con cada síntoma": "SELECT origen, dengue, "
            + ", ".join(
                f"round(100 * avg({name}), 1) AS {name}" for name in FEATURES[3:]
            )
            + " FROM gold.casos_dengue GROUP BY ALL ORDER BY ALL",
        },
    )


def load_training(gold: Path) -> pd.DataFrame:
    """Todas las filas: variables, etiqueta, origen y confirmacion."""
    return pd.read_csv(salida(gold))
