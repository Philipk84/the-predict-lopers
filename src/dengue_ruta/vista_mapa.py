"""Piezas compartidas por las páginas de mapa: colores, fechas, contornos y nombres."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pydeck as pdk

#: desde, etiqueta, color (salvia = baja, amarillo = media, terracota = alta)
NIVELES = (
    (0.00, "Baja (menos de 25 %)", "#B8D6CA"),
    (0.25, "Media (25 a 50 %)", "#F4C64F"),
    (0.50, "Alta (50 % o más)", "#CD3939"),
)
SIN_DATO = "#E4DCC8"  # sin evaluar no es lo mismo que riesgo bajo
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fecha(dia: date) -> str:
    return f"{dia.day} {MESES[dia.month - 1]} {dia.year}"


def rgb(color: str) -> list[int]:
    return [int(color[k : k + 2], 16) for k in (1, 3, 5)]


def color_de(probabilidad: float) -> str:
    return [color for desde, _, color in NIVELES if probabilidad >= desde][-1]


def leyenda(claves: list[tuple[str, str]]) -> str:
    """HTML de la leyenda a partir de pares (texto, color)."""
    return " &nbsp; ".join(
        f"<span style='color:{color};font-size:1.2em'>■</span> {texto}" for texto, color in claves
    )


def leer_contornos(ruta: str) -> list[dict]:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))["features"]


def leer_nombres(ruta: str) -> pd.DataFrame:
    tabla = pd.read_csv(ruta, dtype=str)
    return pd.DataFrame(
        {
            "texto": tabla["nom_mpio"].str.title(),
            "cod": tabla["cod_mpio"],
            "departamento": tabla["dpto"],
            "capital": tabla["cod_mpio"].str.endswith("001"),
            "lon": tabla["longitud"].str.replace(",", ".").astype(float),
            "lat": tabla["latitud"].str.replace(",", ".").astype(float),
        }
    )


def capas_nombres(nombres: pd.DataFrame) -> list[pdk.Layer]:
    """El tamaño va en metros: los nombres crecen (y aparecen) al acercar el mapa."""

    def capa(filas: pd.DataFrame, metros: int, minimo: int, maximo: int) -> pdk.Layer:
        return pdk.Layer(
            "TextLayer",
            filas,
            get_position="[lon, lat]",
            get_text="texto",
            get_size=metros,
            size_units=pdk.types.String("meters"),
            size_min_pixels=minimo,
            size_max_pixels=maximo,
            get_color=[15, 52, 49],
            font_family=pdk.types.String("'Nunito Sans', 'Segoe UI', Arial, sans-serif"),
            font_weight=600,
            font_settings={"sdf": True},
            outline_width=4,
            outline_color=[255, 255, 255],
            character_set=pdk.types.String("auto"),
        )

    return [
        capa(nombres[~nombres["capital"]], metros=5500, minimo=0, maximo=13),
        capa(nombres[nombres["capital"]], metros=14000, minimo=10, maximo=17),
    ]
