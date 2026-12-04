"""Parte 3 · Clínica: cohorte de adultos -> gold.casos_clinicos (entrada del Modelo A).

Los datos por persona quedan en data/gold/clinica/, que git ignora.
El reporte solo tiene cifras agregadas y sí se versiona.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from dengue_ruta import warehouse
from dengue_ruta.config import Paths
from dengue_ruta.quality import Check, publish
from dengue_ruta.warehouse import count

#: Variables que el modelo puede usar: las que una persona puede reportar.
FEATURES = (
    "edad",
    "dias_sintomas",
    "temperatura",
    "dolor_cabeza",
    "dolor_ojos",
    "dolor_muscular",
    "nauseas",
    "erupcion",
    "vomito",
    "dolor_abdominal",
    "sangrado",
    "dificultad_respirar",
    "escalofrios",
    "diarrea",
    "tos",
    "dolor_garganta",
    "secrecion_nasal",
)
ETIQUETA = "dengue"

DECISIONES = (
    "Etiqueta: confirmación por laboratorio definida por el estudio.",
    "Se excluyen pruebas de laboratorio, serotipo, diagnóstico y desenlace (fuga de etiqueta).",
    "Un valor distinto de sí/no queda vacío: desconocido no equivale a ausente.",
    "Dolor muscular o articular se une en dolor_muscular.",
    "Temperatura 36.0 se marca como dudosa porque se repite demasiado.",
    "Es una cohorte de Malasia: no está validada para pacientes de Cali.",
)


def run(paths: Paths, con: duckdb.DuckDBPyConnection) -> list[Check]:
    source = paths.clinica / "dengue-data-05.xls"
    if not source.is_file():
        raise FileNotFoundError("Falta la cohorte. Ejecute: dengue-ruta download cohort")
    raw = pd.read_excel(source, dtype=str)
    con.register("_cohorte", raw)
    con.execute("CREATE OR REPLACE TABLE bronze.clinica AS SELECT * FROM _cohorte")
    con.unregister("_cohorte")
    warehouse.run_sql(con, paths.sql, "clinica")

    total = count(con, "SELECT count(*) FROM gold.casos_clinicos")
    repetidos = count(con, "SELECT count(*) - count(DISTINCT id) FROM gold.casos_clinicos")
    clases = count(con, "SELECT count(DISTINCT dengue) FROM gold.casos_clinicos")
    excluidas = len(raw) - total
    dudosas = count(con, "SELECT sum(temperatura_dudosa) FROM gold.casos_clinicos")
    checks = [
        Check("Cohorte con datos", total > 0, f"{total} personas"),
        Check("Una fila por persona", repetidos == 0, f"{repetidos} repetidas"),
        Check("Hay ambas clases", clases == 2, f"{clases} clases"),
        Check("Filas excluidas", excluidas == 0, f"{excluidas} sin etiqueta o menores", False),
        Check("Temperaturas dudosas", dudosas == 0, f"{dudosas} con 36.0 exacto", False),
    ]
    return publish(
        con,
        table="gold.casos_clinicos",
        output=paths.gold / "clinica" / "casos_clinicos.csv",
        report=paths.gold / "calidad_clinica.md",
        inputs={"bronze.clinica": len(raw)},
        checks=checks,
        decisions=DECISIONES,
        sections={
            "Ejemplos por clase": "SELECT dengue, count(*) AS personas, "
            "round(avg(edad), 1) AS edad_media FROM gold.casos_clinicos GROUP BY dengue "
            "ORDER BY dengue"
        },
    )


def load_training(gold: Path) -> tuple[pd.DataFrame, pd.Series]:
    """Devuelve (X, y) listos para entrenar el Modelo A."""
    data = pd.read_csv(gold / "clinica" / "casos_clinicos.csv")
    return data[list(FEATURES)], data[ETIQUETA]
