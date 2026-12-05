"""Inicio: qué es DengueRuta, para quién es y cómo funciona."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st

from dengue_ruta import sesion

st.title("DengueRuta")
st.markdown(
    "Estimamos en qué partes de Colombia es más probable un brote de dengue en las próximas "
    "semanas, para que las personas se protejan a tiempo y los equipos de salud se preparen "
    "antes de que lleguen los casos."
)

st.subheader("¿Quién eres?")
persona, salud = st.columns(2, gap="medium")
with persona, st.container(border=True):
    st.markdown("#### Vivo en Colombia")
    st.markdown(
        "Quiero ver el riesgo de dengue que se estimó para mi departamento y mi municipio "
        "(datos de 2024) y qué hacer en casa. Si ya me diagnosticaron, saber qué tan grave es."
    )
    st.page_link(
        "pages/5_Mapa_de_riesgo.py", label="Ver el riesgo en mi zona", icon=":material/map:"
    )
    st.page_link(
        "pages/1_Paciente.py",
        label="Ya tengo dengue: ¿qué tan grave es?",
        icon=":material/stethoscope:",
    )
with salud, st.container(border=True):
    st.markdown("#### Trabajo en salud")
    st.markdown(
        "Soy de una secretaría de salud o una IPS y necesito saber dónde actuar primero y "
        "preparar la atención. Es un espacio solo para personal registrado en el ReTHUS."
    )
    if sesion.persona():
        st.page_link(
            "pages/4_Hoy.py", label="Próximas 4 semanas por departamento", icon=":material/event:"
        )
        st.page_link(
            "pages/3_Mapa.py",
            label="Historial por municipio (2023 y 2024)",
            icon=":material/history:",
        )
        st.page_link(
            "pages/2_IPS.py", label="Tablero de la IPS", icon=":material/local_hospital:"
        )
    else:
        st.page_link("acceso.py", label="Ingresar con mi cuenta", icon=":material/lock:")

st.subheader("Cómo funciona")
uno, dos, tres = st.columns(3, gap="medium")
uno.markdown(
    "**1. Contamos los casos.** Usamos los casos de dengue que reporta el Instituto Nacional "
    "de Salud (INS) cada semana, por departamento y por municipio."
)
dos.markdown(
    "**2. Los comparamos con lo normal.** Para cada lugar calculamos cuántos casos son "
    "esperables en esa época del año según sus años anteriores. Si se pasan, hay brote."
)
tres.markdown(
    "**3. Estimamos la probabilidad.** Un modelo entrenado con más de diez años de datos "
    "calcula qué tan probable es superar ese límite en las 4 semanas siguientes."
)

st.subheader("Antes de usarlo")
st.markdown(
    "- Es un prototipo hecho en un hackathon, no un sistema oficial de vigilancia.\n"
    "- «Brote» es una definición de este proyecto, no la clasificación oficial del INS.\n"
    "- No reemplaza una consulta médica. Si tienes fiebre, consulta. Ante una emergencia, "
    "llama al 123."
)
