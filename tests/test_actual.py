from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from dengue_ruta.datos import municipios as datos
from dengue_ruta.extract.boletin import parse, parse_anterior
from dengue_ruta.models import actual, validacion_2026

ROOT = Path(__file__).resolve().parents[1]


def test_districts_are_separated_from_their_department():
    assert actual.territory("76001") == "Cali"
    assert actual.territory("76520") == "Valle del Cauca"
    assert actual.territory("11001") is None


def test_bulletin_table_must_add_up_to_the_national_row():
    rows = "Meta 10 20,0 1,0 3 4\nCali 5 30,0 0,0 1 2\n"
    assert len(parse(rows + "Colombia 15 25,0 0,5 4 6")) == 2
    with pytest.raises(ValueError):
        parse(rows + "Colombia 15 25,0 0,5 4 7")


def test_older_bulletin_table_keeps_thousands_and_checks_the_total():
    texto = (
        "Meta          13 378  29,9    0,9    1 328    1136\n"
        "texto al lado    Santiago de Cali    1 123   36,4    0,8    96    146    más texto\n"
        "Total         14 501  33,0    0,9    1 424    1 282\n"
    )
    filas = parse_anterior(texto, ["Meta", "Cali"])
    assert [(f["entidad"], f["casos_anteriores"], f["casos_recientes"]) for f in filas] == [
        ("Meta", 1328, 1136),
        ("Cali", 96, 146),
    ]
    with pytest.raises(ValueError):
        parse_anterior(texto.replace("1 282", "1 283"), ["Meta", "Cali"])


def test_2026_validation_counts_warnings_and_outbreaks():
    y = pd.Series([True, True, False, False])
    aviso = pd.Series([True, False, True, False])
    resultado = validacion_2026.count(y, aviso)
    assert (resultado["avisos"], resultado["cumplidos"], resultado["escapados"]) == (2, 1, 1)
    assert resultado["precision"] == resultado["sensibilidad"] == resultado["f1"] == 0.5


def test_expected_level_ignores_the_highest_year():
    weeks = datos.calendar()
    index = {key: i for i, key in enumerate(weeks.itertuples(index=False, name=None))}
    cases = np.full((1, len(weeks)), 2.0)
    cases[0, weeks["ano"].to_numpy() == 2022] = 500
    assert np.isclose(actual.expected(cases, index, 2026, 10)[0], 8)


def test_today_page_loads_with_repository_results():
    page = AppTest.from_file(str(ROOT / "app" / "pages" / "4_Hoy.py"), default_timeout=60)
    page.session_state["salud"] = {"nombre": "Prueba", "institucion": "IPS", "profesion": ""}
    assert not page.run().exception
