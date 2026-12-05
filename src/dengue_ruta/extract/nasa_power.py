"""Lluvia y temperatura diarias de NASA POWER, resumidas por semana epidemiológica.

Un punto por celda de la rejilla meteorológica (0,5 x 0,625 grados, unos 55 x 70 km) que
tenga alguna cabecera municipal. Los municipios de una misma celda comparten el valor.

Uso: python -m dengue_ruta.extract.nasa_power
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as datos
from dengue_ruta.extract.http import record_source
from dengue_ruta.weeks import week_start_date

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
VARIABLES = {"PRECTOTCORR": "lluvia_mm", "T2M": "temperatura"}
PASO_LAT, PASO_LON = 0.5, 0.625


def cells(divipola: pd.DataFrame) -> pd.DataFrame:
    """Celda (centro) de cada municipio según las coordenadas de su cabecera."""
    lat = divipola["latitud"].str.replace(",", ".").astype(float)
    lon = divipola["longitud"].str.replace(",", ".").astype(float)
    return pd.DataFrame(
        {
            "cod": divipola["cod_mpio"],
            "lat": (lat / PASO_LAT).round() * PASO_LAT,
            "lon": (lon / PASO_LON).round() * PASO_LON,
        }
    )


def parameters(lat: float, lon: float) -> dict:
    return {
        "parameters": ",".join(VARIABLES),
        "community": "AG",
        "latitude": f"{lat}",
        "longitude": f"{lon}",
        "start": f"{datos.PRIMER_ANO}0101",
        "end": f"{datos.ULTIMO_ANO + 1}0110",  # la última semana puede pasar de año
        "format": "JSON",
    }


def daily(point: tuple[float, float], retries: int = 4) -> pd.DataFrame:
    query = urllib.parse.urlencode(parameters(*point))
    request = urllib.request.Request(
        f"{URL}?{query}", headers={"User-Agent": "open-data-client/1.0"}
    )
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                values = json.loads(response.read())["properties"]["parameter"]
            break
        except OSError:
            if attempt == retries:
                raise
            time.sleep(10 * attempt)
    table = pd.DataFrame({name: values[code] for code, name in VARIABLES.items()})
    table.index = pd.to_datetime(table.index, format="%Y%m%d")
    return table.mask(table <= -990, np.nan)


def weekly(table: pd.DataFrame, weeks: pd.DataFrame) -> pd.DataFrame:
    """Lluvia sumada y temperatura promedio de cada semana epidemiológica."""
    rows = []
    for year, week in weeks.itertuples(index=False, name=None):
        start = pd.Timestamp(week_start_date(year, week))
        days = table.loc[start : start + timedelta(days=6)]
        rows.append(
            (year, week, days["lluvia_mm"].sum(min_count=7), days["temperatura"].mean())
        )
    return pd.DataFrame(rows, columns=["ano", "semana", "lluvia_mm", "temperatura"])


def download(folder: Path, divipola: pd.DataFrame, workers: int = 5) -> int:
    points = sorted(set(cells(divipola)[["lat", "lon"]].itertuples(index=False, name=None)))
    weeks = datos.calendar()
    with ThreadPoolExecutor(workers) as pool:
        tables = []
        for i, table in enumerate(pool.map(daily, points), start=1):
            lat, lon = points[i - 1]
            tables.append(weekly(table, weeks).assign(lat=lat, lon=lon))
            if i % 20 == 0:
                print(f"{i} de {len(points)} celdas", flush=True)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "clima_semanal_nasa.csv.gz"
    out = pd.concat(tables, ignore_index=True).round({"lluvia_mm": 2, "temperatura": 2})
    out.to_csv(path, index=False)
    record_source(path, URL, parameters(0, 0) | {"latitude": "por celda",
                  "longitude": "por celda", "celdas": len(points)}, len(out))  # fmt: skip
    return len(out)


if __name__ == "__main__":
    paths = Paths()
    divipola = pd.read_csv(paths.raw / "municipios" / "divipola.csv", dtype=str)
    print(download(paths.raw / "clima_nasa", divipola), "filas")
