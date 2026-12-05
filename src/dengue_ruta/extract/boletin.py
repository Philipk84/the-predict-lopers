"""Tabla 13 del Boletín Epidemiológico del INS: dengue reciente por departamento y distrito.

Necesita ``pdftotext`` (viene con Git para Windows y con poppler) y el PDF descargado de
https://www.ins.gov.co/buscador-eventos/Paginas/Vista-Boletin-Epidemilogico.aspx

Uso: python -m dengue_ruta.extract.boletin RUTA_DEL_PDF
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from dengue_ruta.config import Paths
from dengue_ruta.extract.http import record_source, write_csv

URL = (
    "https://www.ins.gov.co/buscador-eventos/BoletinEpidemiologico/"
    "2026_Boletin_epidemiologico_semana_47.pdf"
)
PAGINA = 22
ANO, SEMANA_CORTE = 2026, 46  # última semana incluida en el periodo observado
COLUMNS = ("entidad", "total_ano", "pct_alarma", "pct_grave", "casos_se39_42", "casos_se43_46")
FILA = re.compile(r"^(\D+?)\s+(\d+)\s+(\d+,\d)\s+(\d+,\d)\s+(\d+)\s+(\d+)$")


def parse(text: str) -> list[dict]:
    """Filas de la tabla; comprueba que sumen lo mismo que la fila Colombia."""
    rows = []
    for line in text.splitlines():
        match = FILA.match(line.strip())
        if match:
            values = [v.replace(",", ".") for v in match.groups()]
            rows.append(dict(zip(COLUMNS, values, strict=True)))
    national = [r for r in rows if r["entidad"] == "Colombia"]
    rows = [r for r in rows if r["entidad"] != "Colombia"]
    if len(national) != 1:
        raise ValueError("No se encontró la fila Colombia de la tabla 13.")
    for column in ("total_ano", "casos_se39_42", "casos_se43_46"):
        total = sum(int(r[column]) for r in rows)
        if total != int(national[0][column]):
            raise ValueError(f"{column}: las filas suman {total}, no {national[0][column]}.")
    return rows


def extract(pdf: Path, target: Path) -> int:
    command = ["pdftotext", "-f", str(PAGINA), "-l", str(PAGINA), "-raw", "-enc", "UTF-8"]
    text = subprocess.run(
        [*command, str(pdf), "-"], check=True, capture_output=True
    ).stdout.decode("utf-8")
    rows = write_csv(target, COLUMNS, parse(text))
    record_source(target, URL, {"pagina": PAGINA, "tabla": 13}, rows)
    return rows


if __name__ == "__main__":
    destination = Paths().raw / "boletin" / "boletin_2026_se47_tabla13.csv"
    print(extract(Path(sys.argv[1]), destination), "entidades en", destination)
