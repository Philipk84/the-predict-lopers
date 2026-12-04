"""Cohorte clínica de adultos (Malasia, Ngim et al.) para el Modelo A.

El archivo queda en data/raw/clinica/. Cita y condiciones de uso: docs/fuentes.md.
"""

from __future__ import annotations

from pathlib import Path

from dengue_ruta.extract.http import fetch, record_source

URL = (
    "https://raw.githubusercontent.com/ciaran-evans/dengue-generalizability/"
    "main/data/set-05/dengue-data-05.xls"
)


def download(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "dengue-data-05.xls"
    path.write_bytes(fetch(URL))
    record_source(path, URL, {}, rows=None)
    return path
