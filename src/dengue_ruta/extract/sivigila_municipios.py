"""Conteos semanales de dengue por municipio (2007-2024) y coordenadas DIVIPOLA.

Dos conjuntos de datos.gov.co: el histórico (2007-2022) y el reciente (2022-2024).
Se usa el histórico hasta 2022 y el reciente desde 2023; 2022 está en ambos y sirve
para comprobar que coinciden. La comparación queda en ``cruce_2022.json``.

Uso: python -m dengue_ruta.extract.sivigila_municipios
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from dengue_ruta.config import SIVIGILA_DATASET, SOCRATA, Paths
from dengue_ruta.extract.http import fetch, record_source, write_csv

HISTORICO = "4hyg-wa9d"
DIVIPOLA = "gdxc-w37w"
EVENTOS = "cod_eve in ('210','220')"  # dengue y dengue grave
COLUMNS = ("ano", "semana", "cod_eve", "cod_mun_o", "conteo")
LIMITE = 500_000
CRUCE = "cruce_2022.json"


def _rows(dataset: str, where: str) -> tuple[str, dict, list[dict]]:
    url = f"{SOCRATA}/{dataset}.json"
    params = {
        "$select": ",".join(COLUMNS),
        "$where": where,
        "$order": ":id",
        "$limit": str(LIMITE),
    }
    rows = json.loads(fetch(url, params))
    if len(rows) >= LIMITE:
        raise ValueError(f"{dataset}: la consulta llegó al límite de filas y quedaría cortada.")
    return url, params, rows


def _total(rows: list[dict], year: int) -> int:
    return sum(int(float(r["conteo"])) for r in rows if int(r["ano"]) == year)


def guardar_cruce(folder: Path, historico: int, reciente: int) -> dict:
    """Guarda los casos de 2022 según cada conjunto de datos (año que está en los dos)."""
    cruce = {
        "ano": 2022,
        "eventos": "210 (dengue) y 220 (dengue grave)",
        f"casos_{HISTORICO}": historico,
        f"casos_{SIVIGILA_DATASET}": reciente,
        "diferencia": reciente - historico,
        "diferencia_pct": round(100 * (reciente - historico) / historico, 3) if historico else None,
        "calculado_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    folder.mkdir(parents=True, exist_ok=True)
    (folder / CRUCE).write_text(
        json.dumps(cruce, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return cruce


def total_2022(dataset: str) -> int:
    """Casos de 2022 de un conjunto de datos, sumados en el servidor."""
    url = f"{SOCRATA}/{dataset}.json"
    params = {"$select": "sum(conteo) AS total", "$where": f"{EVENTOS} AND ano = '2022'"}
    return int(float(json.loads(fetch(url, params))[0]["total"]))


def download(folder: Path) -> dict:
    url_h, params_h, historico = _rows(HISTORICO, EVENTOS)
    url_r, params_r, reciente = _rows(SIVIGILA_DATASET, EVENTOS)
    cruce = guardar_cruce(folder, _total(historico, 2022), _total(reciente, 2022))

    for name, url, params, rows in (
        ("dengue_municipios_2007_2022", url_h, params_h, [r for r in historico]),
        (
            "dengue_municipios_2023_2024",
            url_r,
            params_r,
            [r for r in reciente if int(r["ano"]) >= 2023],
        ),
    ):
        path = folder / f"{name}.csv"
        record_source(path, url, params, write_csv(path, COLUMNS, rows))

    url = f"{SOCRATA}/{DIVIPOLA}.json"
    params = {"$limit": "5000", "$order": "cod_mpio"}
    path = folder / "divipola.csv"
    columns = ("cod_mpio", "nom_mpio", "dpto", "latitud", "longitud")
    record_source(path, url, params, write_csv(path, columns, json.loads(fetch(url, params))))
    return cruce


if __name__ == "__main__":
    print(download(Paths().raw / "municipios"))
