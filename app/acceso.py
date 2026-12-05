"""Ingreso del personal de salud."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st

from dengue_ruta import acceso, sesion

RETHUS = "https://www.sispro.gov.co/central-prestadores-de-servicios/Pages/ReTHUS-Registro-de-Talento-Humano-en-Salud.aspx"

st.title("Ingreso para personal de salud")
st.markdown(
    "Las páginas para equipos de salud son solo para personas registradas en el ReTHUS, el "
    "Registro Único Nacional del Talento Humano en Salud del Ministerio de Salud. "
    "Cada cuenta la crea una persona administradora después de comprobar ese registro."
)

datos = sesion.persona()
if datos:
    st.success(f"Ya ingresaste como {datos['nombre']} ({datos['institucion']}).")
    st.page_link("pages/4_Hoy.py", label="Ir al aviso por departamento", icon=":material/event:")
    if st.button("Cerrar sesión"):
        sesion.salir()
        st.rerun()
    st.stop()

with st.form("ingreso"):
    documento = st.text_input("Número de documento", help="Cédula, cédula de extranjería o PPT")
    codigo = st.text_input("Código de acceso", type="password", help="Formato XXXX-XXXX")
    enviar = st.form_submit_button("Ingresar", type="primary")

if enviar:
    if not documento.strip() or not codigo.strip():
        st.error("Escribe tu documento y tu código.")
    elif acceso.bloqueada(documento):
        st.error("Demasiados intentos. Espera 15 minutos e inténtalo de nuevo.")
    else:
        persona = acceso.verificar(documento, codigo)
        if persona is None:
            st.error("El documento o el código no son correctos, o la cuenta no está activa.")
        else:
            st.session_state[sesion.CLAVE] = persona
            st.rerun()

with st.expander("No tengo cuenta"):
    st.markdown(
        "- Pide la cuenta a quien administra DengueRuta en tu institución. Necesita tu nombre, "
        "documento, institución y profesión.\n"
        f"- Antes de crearla comprobará tu registro en el [ReTHUS]({RETHUS}), que es una "
        "consulta pública y gratuita.\n"
        "- Si tu información sobre dengue es para tu casa o tu familia, usa **Riesgo en mi "
        "zona**: no necesita cuenta."
    )
