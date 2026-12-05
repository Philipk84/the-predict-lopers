"""Conteos semanales por municipio a partir de los microdatos del Portal Sivigila.

Se descargan a mano en https://portalsivigila.ins.gov.co/Paginas/Buscador.aspx, un archivo
por evento y año (dengue 210 y dengue grave 220). Traen un registro por persona: al
repositorio solo pasan los conteos por año, semana, evento y municipio.

Uso: python -m dengue_ruta.extract.microdatos Datos_2025_210.xlsx [Datos_2025_220.xlsx]
"""

from __future__ import annotations

import re
import sys
import zipfile
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from xml.etree.ElementTree import iterparse

from dengue_ruta.config import Paths
from dengue_ruta.extract.http import record_source, write_csv
from dengue_ruta.extract.sivigila_municipios import COLUMNS

URL = "https://portalsivigila.ins.gov.co/Paginas/Buscador.aspx"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
COLOMBIA = "170"
NECESARIAS = ("ANO", "SEMANA", "COD_EVE", "COD_PAIS_O", "COD_DPTO_O", "COD_MUN_O")


def _columna(referencia: str) -> int:
    numero = 0
    for letra in re.match(r"[A-Z]+", referencia).group():
        numero = numero * 26 + ord(letra) - 64
    return numero - 1


def filas_xlsx(ruta: Path) -> Iterator[list[str]]:
    """Filas de la primera hoja, leídas de a una (sin depender de openpyxl)."""
    with zipfile.ZipFile(ruta) as libro:
        textos: list[str] = []
        if "xl/sharedStrings.xml" in libro.namelist():
            for _, nodo in iterparse(libro.open("xl/sharedStrings.xml")):
                if nodo.tag == NS + "si":
                    textos.append("".join(t.text or "" for t in nodo.iter(NS + "t")))
                    nodo.clear()
        hoja = sorted(n for n in libro.namelist() if n.startswith("xl/worksheets/sheet"))[0]
        for _, nodo in iterparse(libro.open(hoja)):
            if nodo.tag != NS + "row":
                continue
            fila: list[str] = []
            for celda in nodo.findall(NS + "c"):
                if celda.get("r"):
                    fila += [""] * (_columna(celda.get("r")) - len(fila))
                tipo, valor = celda.get("t"), celda.find(NS + "v")
                if tipo == "s":
                    fila.append(textos[int(valor.text)])
                elif tipo == "inlineStr":
                    fila.append("".join(t.text or "" for t in celda.iter(NS + "t")))
                else:
                    fila.append("" if valor is None else valor.text)
            nodo.clear()
            yield fila


def contar(filas: Iterator[list[str]], omitidos: Counter | None = None) -> Counter:
    """Casos por (año, semana, evento, municipio de ocurrencia). Omite los del exterior.

    Si se pasa ``omitidos``, suma en ``omitidos["exterior"]`` los registros que deja por fuera.
    """
    encabezado = next(filas)
    faltan = [c for c in NECESARIAS if c not in encabezado]
    if faltan:
        raise ValueError(f"Faltan columnas: {faltan}")
    posiciones = [encabezado.index(c) for c in NECESARIAS]
    conteos: Counter = Counter()
    for fila in filas:
        ano, semana, evento, pais, departamento, municipio = (fila[i] for i in posiciones)
        if int(pais) != int(COLOMBIA):
            if omitidos is not None:
                omitidos["exterior"] += 1
            continue
        codigo = int(departamento) * 1000 + int(municipio)
        conteos[int(ano), int(semana), int(evento), codigo] += 1
    return conteos


def extract(archivos: list[Path], carpeta: Path) -> list[Path]:
    """Un CSV por año con los conteos de todos los archivos dados."""
    conteos: Counter = Counter()
    omitidos: Counter = Counter()
    for archivo in archivos:
        conteos += contar(filas_xlsx(archivo), omitidos)
    salidas = []
    for ano in sorted({clave[0] for clave in conteos}):
        filas = [
            dict(zip(COLUMNS, (*clave, n), strict=True))
            for clave, n in sorted(conteos.items())
            if clave[0] == ano
        ]
        ruta = carpeta / f"dengue_municipios_{ano}.csv"
        parametros = {
            "archivos": [a.name for a in archivos],
            "eventos": sorted({f["cod_eve"] for f in filas}),
            "casos": sum(f["conteo"] for f in filas),
            "omitidos_exterior": omitidos["exterior"],  # de todos los archivos dados
        }
        record_source(ruta, URL, parametros, write_csv(ruta, COLUMNS, filas))
        salidas.append(ruta)
    return salidas


if __name__ == "__main__":
    for ruta in extract([Path(a) for a in sys.argv[1:]], Paths().raw / "municipios"):
        print(ruta)
