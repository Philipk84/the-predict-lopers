"""Tabla 13 del Boletín Epidemiológico del INS: dengue reciente por departamento y distrito.

Necesita ``pdftotext`` (viene con Git para Windows y con poppler) y el PDF descargado de
https://www.ins.gov.co/buscador-eventos/Paginas/Vista-Boletin-Epidemilogico.aspx

Uso: python -m dengue_ruta.extract.boletin RUTA_DEL_PDF

Los boletines 39 y 43 (para validar con 2026) traen la misma información en otra tabla:
``python -m dengue_ruta.extract.boletin --anteriores``, con los PDF en data/raw/boletin/.
"""

from __future__ import annotations

import csv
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


#: boletín -> (página, última semana incluida). Tabla 16 del 39 y tabla 18 del 43.
ANTERIORES = {39: (30, 38), 43: (31, 42)}
NOMBRES = {"Santiago de Cali": "Cali", "Cartagena de Indias": "Cartagena"}
#: entidad, total, % alarma, % grave, casos del periodo anterior y del último.
#: Un solo espacio separa los miles ("1 328"); dos o más separan columnas.
NUMERO = r"(\d{1,3}(?: \d{3})+|\d+)"


def parse_anterior(text: str, entidades: list[str]) -> list[dict]:
    """Filas de los boletines anteriores; comprueba que sumen lo mismo que la fila Total."""
    alias = {nombre: nombre for nombre in [*entidades, "Total"]}
    alias |= {largo: corto for largo, corto in NOMBRES.items()}
    found: dict[str, dict] = {}
    for line in text.splitlines():
        for written, name in alias.items():
            match = re.search(
                rf"(?:^|\s{{2,}}){re.escape(written)}\s{{2,}}{NUMERO}\s+\d+,\d\s+\d+,\d"
                rf"\s+{NUMERO}\s{{2,}}{NUMERO}(?:\s|$)",
                line,
            )
            if match:
                total, before, recent = (int(v.replace(" ", "")) for v in match.groups())
                found[name] = {"entidad": name, "total_ano": total,
                               "casos_anteriores": before, "casos_recientes": recent}  # fmt: skip
    national = found.pop("Total", None)
    missing = sorted(set(entidades) - set(found))
    if national is None or missing:
        raise ValueError(f"Faltan filas: {missing or 'Total'}")
    for column in ("total_ano", "casos_anteriores", "casos_recientes"):
        total = sum(row[column] for row in found.values())
        if total != national[column]:
            raise ValueError(f"{column}: las filas suman {total}, no {national[column]}.")
    return list(found.values())


def extract_anteriores(folder: Path) -> None:
    with (folder / "boletin_2026_se47_tabla13.csv").open(encoding="utf-8") as file:
        entidades = [row["entidad"] for row in csv.DictReader(file)]
    columns = ("entidad", "total_ano", "casos_anteriores", "casos_recientes")
    for numero, (pagina, hasta) in ANTERIORES.items():
        name = f"2026_Boletin_epidemiologico_semana_{numero}.pdf"
        command = ["pdftotext", "-f", str(pagina), "-l", str(pagina), "-table", "-enc", "UTF-8"]
        text = subprocess.run(
            [*command, str(folder / name), "-"], check=True, capture_output=True
        ).stdout.decode("utf-8")
        target = folder / f"boletin_2026_se{numero}_casos.csv"
        rows = write_csv(target, columns, parse_anterior(text, entidades))
        url = URL.replace("semana_47.pdf", f"semana_{numero}.pdf")
        record_source(target, url, {"pagina": pagina, "datos_hasta_semana": hasta}, rows)
        print(rows, "entidades en", target)


def extract(pdf: Path, target: Path) -> int:
    command = ["pdftotext", "-f", str(PAGINA), "-l", str(PAGINA), "-raw", "-enc", "UTF-8"]
    text = subprocess.run(
        [*command, str(pdf), "-"], check=True, capture_output=True
    ).stdout.decode("utf-8")
    rows = write_csv(target, COLUMNS, parse(text))
    record_source(target, URL, {"pagina": PAGINA, "tabla": 13}, rows)
    return rows


if __name__ == "__main__":
    if sys.argv[1] == "--anteriores":
        extract_anteriores(Paths().raw / "boletin")
        sys.exit()
    destination = Paths().raw / "boletin" / "boletin_2026_se47_tabla13.csv"
    print(extract(Path(sys.argv[1]), destination), "entidades en", destination)
