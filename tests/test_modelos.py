import numpy as np
import pandas as pd

from dengue_ruta.models import clinical
from dengue_ruta.models.common import simplest_within


def test_se_elige_el_mas_simple_cercano_al_mejor():
    mae = {"simple": 10.4, "complejo": 10.0}
    orden = ("simple", "complejo")
    assert simplest_within(mae, orden, tolerance=0.5, higher_is_better=False) == "simple"
    assert simplest_within(mae, orden, tolerance=0.1, higher_is_better=False) == "complejo"


def test_umbral_conserva_la_sensibilidad_pedida():
    y = pd.Series([1] * 10 + [0] * 10)
    probabilidad = np.concatenate([np.linspace(0.1, 1.0, 10), np.linspace(0.0, 0.5, 10)])
    umbral = clinical.threshold_for_sensitivity(y, probabilidad, 0.9)
    assert (probabilidad[:10] >= umbral).sum() == 9


def test_regla_simple_cuenta_criterios_no_sintomas():
    x = pd.DataFrame(0, index=[0, 1], columns=list(clinical.FEATURES))
    x.loc[0, ["dolor_cabeza", "dolor_ojos", "dolor_muscular"]] = 1  # un solo criterio
    x.loc[1, ["erupcion", "nauseas"]] = 1
    assert list(clinical.who_rule_score(x)) == [1, 2]


def test_el_modelo_no_usa_la_fuente_ni_el_tipo_de_prueba():
    assert not {"origen", "confirmacion", "dengue", "temperatura"} & set(clinical.FEATURES)


def test_matriz_de_confusion():
    valores = clinical.evaluate_binary([1, 1, 0, 0], [1, 0, 0, 0])
    assert (valores["vp"], valores["fn"], valores["vn"], valores["fp"]) == (1, 1, 2, 0)
    assert valores["exactitud"] == 0.75
