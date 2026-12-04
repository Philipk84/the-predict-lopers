"""Clima diario ERA5 (Open-Meteo) para un punto de referencia en Cali."""

from __future__ import annotations

import json
from pathlib import Path

from dengue_ruta.config import CLIMA_FIN, CLIMA_INICIO, ERA5_URL, LATITUD, LONGITUD
from dengue_ruta.extract.http import fetch, record_source, write_csv

COLUMNS = ("fecha", "temperatura_media", "precipitacion_mm")


def download(path: Path) -> int:
    params = {
        "latitude": str(LATITUD),
        "longitude": str(LONGITUD),
        "start_date": CLIMA_INICIO.isoformat(),
        "end_date": CLIMA_FIN.isoformat(),
        "daily": "temperature_2m_mean,precipitation_sum",
        "timezone": "America/Bogota",
        "models": "era5",
    }
    daily = json.loads(fetch(ERA5_URL, params))["daily"]
    values = zip(
        daily["time"], daily["temperature_2m_mean"], daily["precipitation_sum"], strict=True
    )
    rows = write_csv(path, COLUMNS, (dict(zip(COLUMNS, row, strict=True)) for row in values))
    record_source(path, ERA5_URL, params, rows)
    return rows
