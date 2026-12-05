"""Sesión del personal de salud en la app (Streamlit)."""

from __future__ import annotations

import streamlit as st

CLAVE = "salud"


def persona() -> dict | None:
    """Datos de quien entró como personal de salud, o None si no ha entrado."""
    return st.session_state.get(CLAVE)


def exigir() -> dict:
    """Detiene la página si no hay sesión. Es una segunda barrera: el menú ya la oculta."""
    datos = persona()
    if datos is None:
        st.error("Esta página es solo para personal de salud. Ingresa desde el inicio.")
        st.stop()
    return datos


def salir() -> None:
    st.session_state.pop(CLAVE, None)
