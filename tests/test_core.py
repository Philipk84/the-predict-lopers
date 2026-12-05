from datetime import date

from dengue_ruta import store, triage
from dengue_ruta.models.clinical import evaluate_binary
from dengue_ruta.weeks import epidemiological_week

SANO = dict.fromkeys((*triage.GRAVEDAD, *triage.ALARMA), False) | {
    "edad": 30,
    "factores": (),
    "tolera_liquidos": True,
    "orino": True,
}


def grupo(**cambios):
    return triage.decidir(SANO | cambios).grupo


def test_cada_signo_de_gravedad_es_grupo_c_sin_pedir_nada_mas():
    for clave, texto in triage.GRAVEDAD.items():
        assert triage.decidir({clave: True}) == triage.Resultado(triage.C, (texto,))


def test_cada_signo_de_alarma_es_grupo_b2():
    graves = dict.fromkeys(triage.GRAVEDAD, False)
    for clave in (*triage.ALARMA, triage.HALLAZGO_MEDICO[0]):
        assert triage.decidir(graves | {clave: True}).grupo == triage.B2


def test_cada_condicion_asociada_o_riesgo_social_es_grupo_b1():
    for clave in (*triage.CONDICIONES, *triage.SOCIALES):
        assert grupo(factores=(clave,)) == triage.B1
    for edad in (0, 17, 65):
        assert grupo(edad=edad) == triage.B1


def test_sin_liquidos_sin_orinar_o_con_dudas_no_se_queda_en_casa():
    assert grupo(tolera_liquidos=False) == triage.B1
    assert grupo(orino=None) == triage.B1
    assert grupo(dificultad_respirar=None) == triage.B1
    assert grupo(dolor_abdominal=None) == triage.B1


def test_grupo_a_solo_con_todo_respondido_y_el_arbol_pide_el_paso_que_falta():
    assert grupo() == triage.A
    assert grupo(edad=64) == triage.A
    datos: dict = {}
    for paso, claves in zip(
        triage.PASOS,
        (triage.GRAVEDAD, triage.ALARMA, ("edad", "factores"), triage.HIDRATACION),
        strict=True,
    ):
        assert triage.decidir(datos) == paso
        datos |= {clave: SANO[clave] for clave in claves}
    assert triage.decidir(datos).grupo == triage.A


def test_preaviso_ordena_urgencias_primero_y_cambia_estado(tmp_path):
    db = tmp_path / "app.db"
    store.crear_preaviso(db, franja=store.FRANJAS[0], prioridad="B1", motivos="x")
    urgente = store.crear_preaviso(db, franja=store.FRANJAS[2], prioridad="C", motivos="y")
    assert store.listar_preavisos(db)[0]["codigo"] == urgente
    store.cambiar_estado(db, urgente, "llegó")
    assert store.listar_preavisos(db)[0]["estado"] == "llegó"


def test_semana_epidemiologica_empieza_en_domingo():
    assert epidemiological_week(date(2022, 1, 2)) == (2022, 1)
    assert epidemiological_week(date(2022, 1, 1)) == (2021, 52)


def test_metricas_binarias():
    resultado = evaluate_binary([1, 1, 0, 0], [1, 0, 0, 1])
    assert (resultado["sensibilidad"], resultado["especificidad"]) == (0.5, 0.5)
