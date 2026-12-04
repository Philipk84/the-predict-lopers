"""Inicio de la app. Ejecutar: streamlit run app/streamlit_app.py"""

import streamlit as st

st.set_page_config(page_title="DengueRuta", page_icon="🦟", layout="wide")
st.title("🦟 DengueRuta")
st.write(
    "Orienta a personas adultas con síntomas compatibles con dengue y ayuda a una IPS de Cali "
    "a prepararse para posibles llegadas."
)
st.warning(
    "Demostración con casos ficticios. No reemplaza una valoración médica. "
    "Ante una emergencia llame al 123."
)
st.page_link("pages/1_Paciente.py", label="Tengo síntomas: ver orientación", icon="🧑")
st.page_link("pages/2_IPS.py", label="Soy personal de la IPS: ver tablero", icon="🏥")
