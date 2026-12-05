"""Vista paciente: árbol de decisión de gravedad para quien ya tiene dengue."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import streamlit as st

from dengue_ruta import store, triage
from dengue_ruta.config import Paths

OPCIONES = {"Sí": True, "No": False, "No sé": None}
TITULOS = {
    "gravedad": "Signos de gravedad",
    "alarma": "Signos de alarma",
    "condiciones": "Edad, enfermedades y situación",
    "liquidos": "Líquidos y orina",
}
AVISOS = {triage.C: st.error, triage.B2: st.error, triage.B1: st.warning, triage.A: st.success}
FALTA = "Te falta responder alguna pregunta."


def preguntar(preguntas: dict[str, str]) -> dict[str, str | None]:
    return {
        clave: st.radio(texto, list(OPCIONES), index=None, horizontal=True, key=clave)
        for clave, texto in preguntas.items()
    }


def avanzar(nuevos: dict) -> None:
    st.session_state.datos = datos | nuevos
    st.rerun()


def paso_signos(preguntas: dict[str, str], extra: tuple[str, str] | None = None) -> None:
    elegidas = preguntar(preguntas)
    marcado = {extra[0]: st.checkbox(extra[1], key=extra[0])} if extra else {}
    if not st.form_submit_button("Continuar", type="primary"):
        return
    respondidas = {k: OPCIONES[v] for k, v in elegidas.items() if v is not None}
    # Con un solo "sí" ya hay resultado: no se obliga a terminar las demás preguntas.
    positivo = any(v is True for v in (*respondidas.values(), *marcado.values()))
    if len(respondidas) < len(preguntas) and not positivo:
        st.error(FALTA)
        return
    avanzar(respondidas | marcado)


def paso_condiciones() -> None:
    edad = st.number_input("Tu edad en años", 0, 110, value=None, step=1, key="edad")
    st.write("Marca todo lo que aplique:")
    factores = []
    for columna, grupo in zip(st.columns(2), (triage.CONDICIONES, triage.SOCIALES), strict=True):
        factores += [k for k, texto in grupo.items() if columna.checkbox(texto, key=k)]
    ninguna = st.checkbox("Ninguna de las anteriores", key="ninguna")
    if not st.form_submit_button("Continuar", type="primary"):
        return
    if edad is None:
        st.error("Escribe tu edad.")
    elif ninguna == bool(factores):
        st.error("Marca lo que aplique o «Ninguna de las anteriores», no ambas cosas.")
    else:
        avanzar({"edad": edad, "factores": tuple(factores)})


def paso_liquidos() -> None:
    elegidas = preguntar(triage.HIDRATACION)
    if not st.form_submit_button("Ver resultado", type="primary"):
        return
    if None in elegidas.values():
        st.error(FALTA)
        return
    avanzar({k: OPCIONES[v] for k, v in elegidas.items()})


def lista(titulo: str, puntos: tuple[str, ...]) -> None:
    if puntos:
        st.markdown(f"**{titulo}**\n" + "\n".join(f"- {p}" for p in puntos))


st.title("Tengo dengue: ¿qué tan grave es?")
st.caption(
    "Solo si ya te diagnosticaron dengue. Orienta según la guía de la OPS; no diagnostica ni "
    "reemplaza la valoración médica. No escribas datos personales. Emergencias: 123."
)

datos = st.session_state.get("datos", {})
resultado = triage.decidir(datos)

if isinstance(resultado, str):
    numero = triage.PASOS.index(resultado) + 1
    st.progress(
        (numero - 1) / len(triage.PASOS),
        text=f"Paso {numero} de {len(triage.PASOS)} como máximo",
    )
    st.subheader(TITULOS[resultado])
    with st.form(f"paso_{resultado}"):
        if resultado == "gravedad":
            paso_signos(triage.GRAVEDAD)
        elif resultado == "alarma":
            paso_signos(triage.ALARMA, triage.HALLAZGO_MEDICO)
        elif resultado == "condiciones":
            paso_condiciones()
        else:
            paso_liquidos()
else:
    guia = triage.GUIAS[resultado.grupo]
    AVISOS[resultado.grupo](f"### Grupo {resultado.grupo}: {guia.titulo}\n{guia.nombre}")
    lista("Por qué", resultado.motivos)
    lista("Qué hacer", guia.hacer)
    lista("Qué evitar", guia.evitar)
    lista("Vuelve o consulta de inmediato si aparece", guia.volver)
    if resultado.grupo in (triage.A, triage.B1):
        st.info("El momento de más cuidado suele ser cuando baja la fiebre.")
    st.caption(
        f"Fuente: OPS, Dengue: guías para la atención de enfermos en la Región de las Américas, "
        f"2.ª ed., 2016, págs. {guia.paginas}."
    )

    st.subheader("Preaviso voluntario a la IPS")
    if "codigo" in st.session_state:
        st.info(f"Preaviso enviado. Tu código es **{st.session_state.codigo}**.")
    else:
        st.write("Si piensas ir, puedes avisar. No reserva turno y no debe demorar tu salida.")
        franja = st.selectbox("¿Cuándo planeas llegar?", store.FRANJAS)
        if st.button("Enviar preaviso"):
            st.session_state.codigo = store.crear_preaviso(
                Paths().app_db,
                franja=franja,
                prioridad=resultado.grupo,
                motivos="; ".join(resultado.motivos),
            )
            st.rerun()

if datos and st.button("Empezar de nuevo"):
    st.session_state.pop("datos", None)
    st.session_state.pop("codigo", None)
    st.rerun()

with st.expander("Cómo se decide"):
    st.graphviz_chart(triage.ARBOL)
    st.markdown(
        "Se pregunta en este orden y se detiene en el primer grupo que se cumpla. Son reglas "
        "fijas tomadas de la guía de la OPS (págs. 35-39 y 49-52), no un modelo de inteligencia "
        "artificial, y falta que las revise personal de salud.\n\n"
        "**Decisiones del equipo que van más allá de la guía:** desmayo, confusión o convulsiones "
        "cuentan como grupo C; los puntos rojos en la piel, como signo de alarma; no tolerar "
        "líquidos o no orinar lleva a consulta; menores de 18 y personas de 65 o más no quedan en "
        "A; y un «No sé» impide quedar en A."
    )
