"""Población municipal del DANE (proyecciones con base en el censo 2018), total por año.

Lee los libros de Excel publicados por el DANE sin librerías adicionales.

Uso: python -m dengue_ruta.extract.poblacion
"""

from __future__ import annotations

import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pandas as pd

from dengue_ruta.config import Paths
from dengue_ruta.extract.http import record_source

BASE = "https://www.dane.gov.co/files/censo2018/proyecciones-de-poblacion/Municipal/"
#: archivo y número de la hoja que trae la tabla
LIBROS = {
    "DCD-area-proypoblacion-Mun-2005-2017_VP.xlsx": 1,
    "PPED-AreaMun-2018-2042_VP.xlsx": 3,
}
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def rows(path: Path, sheet: int):
    """Filas de una hoja como {letra de columna: texto}."""
    with zipfile.ZipFile(path) as book:
        shared = [
            "".join(t.text or "" for t in item.iter(f"{NS}t"))
            for item in ET.fromstring(book.read("xl/sharedStrings.xml")).iter(f"{NS}si")
        ]
        with book.open(f"xl/worksheets/sheet{sheet}.xml") as xml:
            for _, element in ET.iterparse(xml):
                if element.tag != f"{NS}row":
                    continue
                row = {}
                for cell in element.findall(f"{NS}c"):
                    value = cell.find(f"{NS}v")
                    if value is not None:
                        text = value.text
                        if cell.get("t") == "s":
                            text = shared[int(text)]
                        row[cell.get("r").rstrip("0123456789")] = text
                element.clear()
                yield row


def read(path: Path, sheet: int) -> pd.DataFrame:
    """Columnas cod, ano, poblacion (filas de área "Total")."""
    columns, out = None, []
    for row in rows(path, sheet):
        names = {str(text).strip().upper(): letter for letter, text in row.items()}
        if columns is None:
            if "MPIO" in names and "AÑO" in names:
                population = names.get("TOTAL") or names.get("POBLACIÓN")
                area = names["ÁREA GEOGRÁFICA"]
                columns = (names["MPIO"], names["AÑO"], area, population)
            continue
        code, year, area, population = (row.get(letter) for letter in columns)
        if code and str(area).strip() == "Total":
            out.append((str(code).zfill(5), int(float(year)), float(population)))
    if not out:
        raise ValueError(f"No se encontró la tabla de población en {path.name}.")
    return pd.DataFrame(out, columns=["cod", "ano", "poblacion"])


def load(folder: Path) -> pd.DataFrame:
    return pd.concat([read(folder / name, sheet) for name, sheet in LIBROS.items()])


def download(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name in LIBROS:
        request = urllib.request.Request(
            BASE + name, headers={"User-Agent": "open-data-client/1.0"}
        )
        with urllib.request.urlopen(request, timeout=300) as response:
            (folder / name).write_bytes(response.read())
        record_source(folder / name, BASE + name, {}, None)


if __name__ == "__main__":
    download(Paths().raw / "poblacion")
