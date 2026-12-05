"""Inicio de la app. Ejecutar: streamlit run app/streamlit_app.py"""

import streamlit as st

st.set_page_config(page_title="DengueRuta", page_icon="🦟", layout="wide")
st.title("🦟 DengueRuta")
st.write(
    "Alerta temprana de brotes de dengue para secretarías de salud en Colombia, con orientación "
    "para personas con síntomas y preparación de una IPS de Cali."
)
st.warning(
    "Prototipo. Paciente e IPS usan casos ficticios y no reemplazan una valoración médica. "
    "Ante una emergencia llame al 123."
)
st.page_link("pages/1_Paciente.py", label="Tengo síntomas: ver orientación", icon="🧑")
st.page_link("pages/2_IPS.py", label="Soy personal de la IPS: ver tablero", icon="🏥")
st.page_link("pages/4_Hoy.py", label="Secretaría de salud: próximas 4 semanas", icon="🚨")
st.page_link("pages/3_Mapa.py", label="Secretaría de salud: historial por municipio", icon="🗺️")
