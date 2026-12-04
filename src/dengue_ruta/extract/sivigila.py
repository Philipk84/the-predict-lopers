"""Conteos semanales de dengue (evento 210) en Cali, SIVIGILA vía datos.gov.co."""

from __future__ import annotations

import json
from pathlib import Path

from dengue_ruta.config import EVENTO_DENGUE, MUNICIPIO, SIVIGILA_DATASET, SOCRATA
from dengue_ruta.extract.http import fetch, record_source, write_csv

COLUMNS = ("cod_eve", "cod_mun_o", "ano", "semana", "conteo")


def download(path: Path) -> int:
    url = f"{SOCRATA}/{SIVIGILA_DATASET}.json"
    params = {
        "cod_eve": EVENTO_DENGUE,
        "cod_mun_o": MUNICIPIO,
        "$order": "ano, semana",
        "$limit": "50000",
    }
    rows = write_csv(path, COLUMNS, json.loads(fetch(url, params)))
    record_source(path, url, params, rows)
    return rows
