"""La limpieza se puede verificar: cada caso crudo queda usado o contado como descartado."""

import json

import pandas as pd

from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as datos
from dengue_ruta.weeks import weeks_in_year

CARPETA = Paths().raw / "municipios"


def crudo() -> pd.DataFrame:
    archivos = sorted(CARPETA.glob("dengue_municipios_*.csv"))
    return pd.concat([pd.read_csv(a) for a in archivos], ignore_index=True)


def test_los_archivos_crudos_son_validos():
    filas = crudo()
    assert not filas.isna().any().any()
    assert set(filas["cod_eve"]) <= {210, 220}
    assert (filas["conteo"] > 0).all()
    assert all(1 <= s <= weeks_in_year(a) for a, s in zip(filas.ano, filas.semana, strict=True))
    assert not filas.duplicated(["ano", "semana", "cod_eve", "cod_mun_o"]).any()


def test_las_cuentas_de_casos_cuadran():
    series, calidad = datos.load(Paths().raw, datos.ANO_MAPA)
    descartados = (
        calidad["casos_sin_municipio"]
        + calidad["casos_semana_invalida"]
        + calidad["casos_municipios_nuevos"]
    )
    assert crudo()["conteo"].sum() == series.casos.sum() + descartados
    assert series.casos.sum() == calidad["casos_salida"]


def test_los_dos_conjuntos_coinciden_en_el_ano_comun():
    cruce = json.loads((CARPETA / "cruce_2022.json").read_text(encoding="utf-8"))
    assert cruce["diferencia"] == 0
