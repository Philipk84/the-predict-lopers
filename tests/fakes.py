"""Generadores de fuentes inventadas, con las mismas columnas que las reales."""

from datetime import timedelta

from dengue_ruta.extract.http import write_csv
from dengue_ruta.weeks import week_start_date

ANOS = (2022, 2023, 2024)


def write_casos(paths):
    rows = [
        {"cod_eve": "210", "cod_mun_o": "76001", "ano": ano, "semana": semana,
         "conteo": 50 + (semana % 13) * 10}
        for ano in ANOS
        for semana in range(1, 53)
    ]
    write_csv(paths.sivigila, rows[0], rows)


def write_clima(paths):
    rows = [
        {"fecha": week_start_date(ano, semana) + timedelta(days=d),
         "temperatura_media": 23 + d % 2, "precipitacion_mm": 1.0}
        for ano in ANOS
        for semana in range(1, 53)
        for d in range(7)
    ]
    write_csv(paths.era5, rows[0], rows)
