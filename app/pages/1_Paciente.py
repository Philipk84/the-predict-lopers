"""Vista paciente: cuestionario, orientación explicada y preaviso voluntario."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import streamlit as st

from dengue_ruta import store, triage
from dengue_ruta.config import Paths

OPCIONES = {"No": False, "Sí": True, "No sé": None}


def preguntar(grupo: dict[str, str]) -> dict[str, bool | None]:
    return {
        clave: OPCIONES[st.radio(texto, list(OPCIONES), index=2, horizontal=True, key=clave)]
        for clave, texto in grupo.items()
    }


st.title("Orientación para pacientes")
st.caption("Demo con casos ficticios. No ingrese datos personales. Emergencias: 123.")

with st.form("cuestionario"):
    edad = st.number_input("Edad", 0, 110, value=None, step=1)
    dias = st.number_input("Días desde que empezaron los síntomas", 0, 30, value=None, step=1)
    temperatura = st.number_input(
        "Temperatura medida en °C (déjela vacía si no la tomó)", 34.0, 43.0, value=None, step=0.1
    )
    st.subheader("Señales de alarma")
    respuestas = preguntar(triage.SENALES_ALARMA)
    st.subheader("Otros síntomas")
    respuestas |= preguntar(triage.SINTOMAS)
    st.subheader("Factores de riesgo")
    respuestas |= preguntar(triage.RIESGOS)
    enviado = st.form_submit_button("Ver orientación", type="primary")

if enviado:
    st.session_state.orientacion = triage.orientar(
        edad=edad, dias_sintomas=dias, temperatura=temperatura, respuestas=respuestas
    )
    st.session_state.pop("codigo", None)

orientacion = st.session_state.get("orientacion")
if orientacion:
    mostrar = {
        triage.URGENCIAS: st.error,
        triage.PRIORITARIA: st.warning,
        triage.CASA: st.success,
    }[orientacion.ruta]
    mostrar(f"**{orientacion.titulo}**\n\n" + "\n".join(f"- {m}" for m in orientacion.motivos))
    if orientacion.ruta == triage.CASA:
        st.write(
            "Tome líquidos, descanse y evite ibuprofeno y aspirina. Si aparece cualquier señal "
            "de alarma, acuda a urgencias."
        )

    st.subheader("Preaviso voluntario a la IPS")
    if "codigo" in st.session_state:
        st.info(f"Preaviso enviado. Su código es **{st.session_state.codigo}**.")
    else:
        st.write("Si piensa acudir, puede avisar. No reserva turno y no debe demorar su salida.")
        franja = st.selectbox("¿Cuándo planea llegar?", store.FRANJAS)
        if st.button("Enviar preaviso"):
            st.session_state.codigo = store.crear_preaviso(
                Paths().app_db,
                franja=franja,
                prioridad=orientacion.ruta,
                motivos="; ".join(orientacion.motivos),
            )
            st.rerun()
