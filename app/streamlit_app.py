"""DengueRuta. Ejecutar: streamlit run app/streamlit_app.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st

from dengue_ruta import sesion

st.set_page_config(page_title="DengueRuta", layout="wide")

inicio = st.Page("inicio.py", title="Inicio", icon=":material/home:", default=True)
personas = st.Page(
    "pages/5_Mapa_de_riesgo.py", title="Riesgo en mi zona", icon=":material/map:", url_path="riesgo"
)
dengue = st.Page(
    "pages/1_Paciente.py",
    title="Tengo dengue",
    icon=":material/stethoscope:",
    url_path="tengo-dengue",
)
paginas = {"": [inicio], "Para personas": [personas, dengue]}

if sesion.persona():
    paginas["Para equipos de salud"] = [
        st.Page(
            "pages/4_Hoy.py",
            title="Próximas 4 semanas",
            icon=":material/event:",
            url_path="proximas-semanas",
        ),
        st.Page(
            "pages/3_Mapa.py",
            title="Historial por municipio",
            icon=":material/history:",
            url_path="historial",
        ),
        st.Page(
            "pages/2_IPS.py",
            title="Tablero de la IPS",
            icon=":material/local_hospital:",
            url_path="ips",
        ),
        st.Page("acceso.py", title="Mi sesión", icon=":material/person:", url_path="sesion"),
    ]
else:
    paginas["Para equipos de salud"] = [
        st.Page("acceso.py", title="Ingresar", icon=":material/lock:", url_path="ingresar")
    ]

actual = st.navigation(paginas)
if (persona := sesion.persona()) is not None:
    st.sidebar.caption(f"{persona['nombre']} · {persona['institucion']}")
    if st.sidebar.button("Cerrar sesión"):
        sesion.salir()
        st.rerun()
actual.run()
