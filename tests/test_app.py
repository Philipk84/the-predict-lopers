from pathlib import Path

from streamlit.testing.v1 import AppTest

from dengue_ruta import triage

APP = Path(__file__).resolve().parents[1] / "app"


def test_inicio_lleva_a_cada_tipo_de_usuario():
    pagina = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    assert not pagina.exception
    textos = " ".join(m.value for m in pagina.markdown)
    assert "Vivo en Colombia" in textos and "Trabajo en salud" in textos


def abrir_paciente():
    return AppTest.from_file(str(APP / "pages" / "1_Paciente.py"), default_timeout=30).run()


def responder(pagina, claves, valor):
    for clave in claves:
        pagina.radio(key=clave).set_value(valor)


def test_un_signo_de_gravedad_da_grupo_c():
    pagina = abrir_paciente()
    pagina.button[0].click().run()
    assert pagina.error[0].value == "Te falta responder alguna pregunta."
    pagina.radio(key="sangrado_grave").set_value("Sí")
    pagina.button[0].click().run()
    assert not pagina.exception
    assert "Grupo C" in pagina.error[0].value


def test_los_cuatro_pasos_sin_riesgos_dan_grupo_a():
    pagina = abrir_paciente()
    responder(pagina, triage.GRAVEDAD, "No")
    pagina.button[0].click().run()
    responder(pagina, triage.ALARMA, "No")
    pagina.button[0].click().run()
    pagina.number_input(key="edad").set_value(30)
    pagina.checkbox(key="ninguna").check()
    pagina.button[0].click().run()
    responder(pagina, triage.HIDRATACION, "Sí")
    pagina.button[0].click().run()
    assert not pagina.exception
    assert "Grupo A" in pagina.success[0].value


def test_sin_sesion_el_inicio_ofrece_ingresar_y_no_las_paginas_de_salud():
    pagina = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    destinos = [link.proto.page for link in pagina.get("page_link")]
    assert "ingresar" in destinos and "tengo-dengue" in destinos
    assert not {"departamentos", "historial", "ips"} & set(destinos)


def test_con_sesion_el_inicio_lleva_a_las_paginas_de_salud():
    pagina = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30)
    pagina.session_state["salud"] = {"nombre": "Ana", "institucion": "IPS", "profesion": ""}
    destinos = [link.proto.page for link in pagina.run().get("page_link")]
    assert {"departamentos", "historial", "ips"} <= set(destinos)
    assert "ingresar" not in destinos


def test_riesgo_en_mi_zona_orienta_a_urgencias():
    pagina = AppTest.from_file(str(APP / "pages" / "5_Mapa_de_riesgo.py"), default_timeout=30)
    assert not pagina.run().exception
    aviso = pagina.info[0].value
    assert "2023 a 2025" in aviso and "no describe la situación de hoy" in aviso
    assert "urgencias" in pagina.error[0].value.lower()


def test_tablero_ips_solo_abre_con_sesion():
    pagina = AppTest.from_file(str(APP / "pages" / "2_IPS.py"), default_timeout=30).run()
    assert "solo para personal de salud" in pagina.error[0].value
    pagina = AppTest.from_file(str(APP / "pages" / "2_IPS.py"), default_timeout=30)
    pagina.session_state["salud"] = {"nombre": "Prueba", "institucion": "IPS", "profesion": ""}
    pagina.run()
    assert not pagina.exception and not pagina.error
    assert pagina.header
