"""Observaciones IDEAM de estaciones en Cali (datos.gov.co), agregadas por día en el servidor.

Es la fuente climática que sugiere el reto. Sus estaciones automáticas tienen huecos
largos en Cali, por eso se usa como complemento de ERA5 y se reporta su cobertura.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from dengue_ruta.config import CLIMA_FIN, CLIMA_INICIO, IDEAM_DATASETS, SOCRATA
from dengue_ruta.extract.http import fetch, record_source, write_csv

COLUMNS = ("variable", "codigoestacion", "fecha", "valor", "n_lecturas")
FILTRO_CALI = (
    "departamento in ('VALLE DEL CAUCA','Valle Del Cauca') AND municipio in ('CALI','Cali')"
)


def half_years(start: date, end: date) -> list[tuple[date, date]]:
    """Divide el periodo en semestres para que cada consulta termine a tiempo."""
    ranges = []
    while start <= end:
        following = date(start.year, 7, 1) if start.month < 7 else date(start.year + 1, 1, 1)
        ranges.append((start, min(following - timedelta(days=1), end)))
        start = following
    return ranges


def download(path: Path, *, start: date = CLIMA_INICIO, end: date = CLIMA_FIN) -> int:
    records: list[dict] = []
    for variable, dataset in IDEAM_DATASETS.items():
        aggregate = "sum" if variable == "precipitacion" else "avg"
        for first, last in half_years(start, end):
            params = {
                "$select": "codigoestacion, date_trunc_ymd(fechaobservacion) AS fecha, "
                f"{aggregate}(valorobservado) AS valor, count(*) AS n_lecturas",
                "$where": f"fechaobservacion between '{first}T00:00:00' and '{last}T23:59:59' "
                f"AND {FILTRO_CALI}",
                "$group": "codigoestacion, fecha",
                "$order": "fecha, codigoestacion",
                "$limit": "50000",
            }
            page = json.loads(fetch(f"{SOCRATA}/{dataset}.json", params))
            print(f"  IDEAM {variable} {first} a {last}: {len(page)} filas", flush=True)
            records += [{**row, "variable": variable, "fecha": row["fecha"][:10]} for row in page]
    rows = write_csv(path, COLUMNS, records)
    source = {"datasets": IDEAM_DATASETS, "filtro": FILTRO_CALI, "desde": str(start),
              "hasta": str(end)}
    record_source(path, SOCRATA, source, rows)
    return rows
