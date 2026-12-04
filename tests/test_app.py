from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"


def test_paginas_cargan_y_alarma_orienta_a_urgencias():
    assert not AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run().exception
    pagina = AppTest.from_file(str(APP / "pages" / "1_Paciente.py"), default_timeout=30).run()
    pagina.radio(key="sangrado").set_value("Sí")
    pagina.button[0].click().run()
    assert not pagina.exception
    assert "urgencias" in pagina.error[0].value.lower()
