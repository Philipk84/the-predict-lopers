from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"


def test_inicio_lleva_a_cada_tipo_de_usuario():
    pagina = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    assert not pagina.exception
    textos = " ".join(m.value for m in pagina.markdown)
    assert "Vivo en Colombia" in textos and "Trabajo en salud" in textos


def test_sin_sesion_el_inicio_ofrece_ingresar_y_no_las_paginas_de_salud():
    pagina = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    destinos = [link.proto.page for link in pagina.get("page_link")]
    assert "ingresar" in destinos
    assert "proximas-semanas" not in destinos and "historial" not in destinos


def test_con_sesion_el_inicio_lleva_a_las_paginas_de_salud():
    pagina = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30)
    pagina.session_state["salud"] = {"nombre": "Ana", "institucion": "IPS", "profesion": ""}
    destinos = [link.proto.page for link in pagina.run().get("page_link")]
    assert "proximas-semanas" in destinos and "historial" in destinos
    assert "ingresar" not in destinos


def test_riesgo_en_mi_zona_orienta_a_urgencias():
    pagina = AppTest.from_file(str(APP / "pages" / "5_Mapa_de_riesgo.py"), default_timeout=30)
    assert not pagina.run().exception
    assert "urgencias" in pagina.error[0].value.lower()
