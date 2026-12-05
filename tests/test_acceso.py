from datetime import datetime, timedelta
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dengue_ruta import acceso

APP = Path(__file__).resolve().parents[1] / "app"


@pytest.fixture(autouse=True)
def archivo(tmp_path, monkeypatch):
    monkeypatch.setenv(acceso.ENV_RUTA, str(tmp_path / "cuentas.json"))


def test_codigo_correcto_entra_y_no_queda_guardado():
    codigo = acceso.crear("1.234.567", "Ana Gómez", "Secretaría de Salud", "Enfermera")
    assert acceso.ruta().read_text(encoding="utf-8").count(codigo.replace("-", "")) == 0
    persona = acceso.verificar("1234567", codigo.lower())
    assert persona == {
        "nombre": "Ana Gómez",
        "institucion": "Secretaría de Salud",
        "profesion": "Enfermera",
    }


def test_codigo_o_documento_equivocados_no_entran():
    codigo = acceso.crear("1234567", "Ana", "IPS")
    assert acceso.verificar("1234567", "AAAA-AAAA") is None
    assert acceso.verificar("7654321", codigo) is None


def test_cinco_fallos_bloquean_aunque_luego_el_codigo_sea_bueno():
    codigo = acceso.crear("1234567", "Ana", "IPS")
    ahora = datetime(2026, 12, 5, 10, 0)
    for _ in range(acceso.MAX_FALLOS):
        assert acceso.verificar("1234567", "AAAA-AAAA", ahora) is None
    assert acceso.bloqueada("1234567", ahora)
    assert acceso.verificar("1234567", codigo, ahora) is None
    assert acceso.verificar("1234567", codigo, ahora + timedelta(minutes=16)) is not None


def test_cuenta_revocada_no_entra():
    codigo = acceso.crear("1234567", "Ana", "IPS")
    assert acceso.revocar("1234567")
    assert acceso.verificar("1234567", codigo) is None


def test_la_orden_crear_exige_haber_consultado_el_rethus():
    with pytest.raises(SystemExit):
        acceso.main(["crear", "--documento", "1234567", "--nombre", "A", "--institucion", "B"])


def test_pagina_de_ingreso_deja_entrar_solo_con_codigo_valido():
    codigo = acceso.crear("1234567", "Ana Gómez", "Secretaría de Salud")
    pagina = AppTest.from_file(str(APP / "acceso.py"), default_timeout=30).run()
    pagina.text_input[0].set_value("1234567")
    pagina.text_input[1].set_value("AAAA-AAAA")
    pagina.button[0].click().run()
    assert pagina.error and "salud" not in pagina.session_state
    pagina.text_input[1].set_value(codigo)
    pagina.button[0].click().run()
    assert pagina.session_state["salud"]["nombre"] == "Ana Gómez"


def test_paginas_de_salud_se_detienen_sin_sesion():
    for archivo in ("4_Hoy.py", "3_Mapa.py"):
        pagina = AppTest.from_file(str(APP / "pages" / archivo), default_timeout=60).run()
        assert pagina.error and "personal de salud" in pagina.error[0].value, archivo


def test_paginas_de_salud_cargan_con_sesion():
    for archivo in ("4_Hoy.py", "3_Mapa.py"):
        pagina = AppTest.from_file(str(APP / "pages" / archivo), default_timeout=60)
        pagina.session_state["salud"] = {"nombre": "Ana", "institucion": "IPS", "profesion": ""}
        assert not pagina.run().exception, archivo
