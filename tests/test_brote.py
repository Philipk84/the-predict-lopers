from pathlib import Path

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from dengue_ruta.datos import mapa
from dengue_ruta.datos import municipios as datos
from dengue_ruta.models.brote import top_flags


def make_series(cases: np.ndarray) -> datos.Series:
    n = len(cases)
    places = pd.DataFrame(
        {
            "cod": [f"{i:05d}" for i in range(n)],
            "nombre": [f"m{i}" for i in range(n)],
            "departamento": ["A"] * n,
            "lat": np.arange(n, dtype=float),
            "lon": np.zeros(n),
        }
    )
    return datos.Series(places, datos.calendar(), cases)


def test_missing_weeks_are_zero_and_unknown_codes_are_dropped():
    counts = pd.DataFrame(
        {
            "ano": [2007, 2007, 2007],
            "semana": [1, 1, 3],
            "cod_eve": [210, 220, 210],
            "cod_mun_o": [5001, 5001, 99999],
            "conteo": [2, 1, 7],
        }
    )
    divipola = pd.DataFrame(
        {
            "cod_mpio": ["05001"],
            "nom_mpio": ["MEDELLÍN"],
            "dpto": ["ANTIOQUIA"],
            "latitud": ["6,2"],
            "longitud": ["-75,5"],
        }
    )
    series, quality = datos.build_series(counts, divipola)
    assert series.casos[0, 0] == 3
    assert series.casos.sum() == 3
    assert quality["casos_sin_municipio"] == 7


def test_endemic_limit_of_constant_history_is_the_four_week_total():
    weeks = datos.calendar()
    limit = datos.endemic_limit(np.full((1, len(weeks)), 3.0), weeks)
    column = weeks.index[(weeks["ano"] == 2015) & (weeks["semana"] == 10)][0]
    assert np.isclose(limit[0, column], 12)


def test_features_do_not_change_when_the_future_changes():
    weeks = datos.calendar()
    cases = np.random.default_rng(0).poisson(10, (12, len(weeks))).astype(float)
    cut = weeks.index[(weeks["ano"] == 2018) & (weeks["semana"] == 20)][0]
    changed = cases.copy()
    changed[:, cut + 1 :] += 500
    before = datos.build_table(make_series(cases))
    after = datos.build_table(make_series(changed))
    variables = before.attrs["variables"]
    pd.testing.assert_frame_equal(
        before.loc[before["t"] == cut, variables].reset_index(drop=True),
        after.loc[after["t"] == cut, variables].reset_index(drop=True),
    )
    assert after.loc[after["t"] == cut, "brote"].all()


def test_top_flags_marks_the_highest_scores_of_each_week():
    weeks = np.array([1, 1, 1, 2, 2])
    score = np.array([0.1, 0.9, 0.5, 0.2, 0.8])
    assert top_flags(weeks, score, {1: 2, 2: 1}).tolist() == [False, True, True, False, True]


def test_pagina_del_mapa_carga_y_permite_revelar_lo_que_paso():
    page = Path(__file__).resolve().parents[1] / "app" / "pages" / "3_Mapa.py"
    app = AppTest.from_file(str(page), default_timeout=60)
    app.session_state["salud"] = {"nombre": "Prueba", "institucion": "IPS", "profesion": ""}
    app.run()
    assert not app.exception
    app.toggle(key="revelar").set_value(True).run()
    app.toggle(key="nuevos").set_value(True).run()
    assert not app.exception


def test_contains_and_simplify_keep_the_shape():
    ring = [[0, 0], [1, 0], [2, 0], [2, 2], [0, 2], [0, 0]]
    simple = mapa.simplify(ring)
    assert len(simple) == 5  # el punto alineado sobra
    assert mapa.contains([[simple]], 1, 1)
    assert not mapa.contains([[simple]], 3, 1)
