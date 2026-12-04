from datetime import date

from dengue_ruta import store, triage
from dengue_ruta.models.clinical import evaluate_binary
from dengue_ruta.weeks import epidemiological_week

SIN_ALARMAS = dict.fromkeys((*triage.SENALES_ALARMA, *triage.RIESGOS), False)


def orientar(**cambios):
    base = {"edad": 30, "dias_sintomas": 1, "temperatura": 37.0, "respuestas": SIN_ALARMAS}
    return triage.orientar(**(base | cambios))


def test_cualquier_senal_de_alarma_va_a_urgencias_aunque_falten_datos():
    for clave, texto in triage.SENALES_ALARMA.items():
        resultado = triage.orientar(
            edad=None, dias_sintomas=None, temperatura=None, respuestas={clave: True}
        )
        assert resultado.ruta == triage.URGENCIAS
        assert resultado.motivos == (texto,)


def test_datos_faltantes_o_riesgo_nunca_autorizan_casa():
    assert orientar(respuestas=SIN_ALARMAS | {"sangrado": None}).ruta == triage.PRIORITARIA
    assert orientar(temperatura=None).ruta == triage.PRIORITARIA
    assert orientar(edad=70).ruta == triage.PRIORITARIA


def test_casa_solo_con_todo_respondido_y_sin_riesgo():
    assert orientar().ruta == triage.CASA


def test_preaviso_ordena_urgencias_primero_y_cambia_estado(tmp_path):
    db = tmp_path / "app.db"
    store.crear_preaviso(db, franja=store.FRANJAS[0], prioridad="prioritaria", motivos="x")
    urgente = store.crear_preaviso(db, franja=store.FRANJAS[2], prioridad="urgencias", motivos="y")
    assert store.listar_preavisos(db)[0]["codigo"] == urgente
    store.cambiar_estado(db, urgente, "llegó")
    assert store.listar_preavisos(db)[0]["estado"] == "llegó"


def test_semana_epidemiologica_empieza_en_domingo():
    assert epidemiological_week(date(2022, 1, 2)) == (2022, 1)
    assert epidemiological_week(date(2022, 1, 1)) == (2021, 52)


def test_metricas_binarias():
    resultado = evaluate_binary([1, 1, 0, 0], [1, 0, 0, 1])
    assert (resultado["sensibilidad"], resultado["especificidad"]) == (0.5, 0.5)
