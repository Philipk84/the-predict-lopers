"""Riesgo en mi zona: mapa por departamento con ficha de sus municipios, en la misma fecha."""

import json
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from dengue_ruta.config import Paths
from dengue_ruta.vista_mapa import fecha
from dengue_ruta.weeks import week_start_date

PLANTILLA = Path(__file__).resolve().parents[1] / "mapa_ficha.html"
INICIAL = "Valle del Cauca"

st.title("Riesgo de dengue en tu zona")

paths = Paths()
archivos = {
    "departamentos": paths.gold / "actual" / "probabilidades_departamento.csv",
    "brote": paths.gold / "brote" / "probabilidades_brote.csv",
    "mapa": paths.gold / "mapa" / "mapa_ligero.json",
}
faltan = [str(ruta.relative_to(paths.root)) for ruta in archivos.values() if not ruta.is_file()]
if faltan:
    st.info("Faltan archivos: " + ", ".join(faltan))
    st.stop()


@st.cache_data
def preparar(version: tuple[float, ...]) -> tuple[str, dict]:
    departamentos = pd.read_csv(archivos["departamentos"])
    brote = pd.read_csv(archivos["brote"], dtype={"cod": str})
    geo = json.loads(archivos["mapa"].read_text(encoding="utf-8"))

    ano = int(brote["ano"].max())  # último aviso municipal disponible
    semana = int(brote.loc[brote["ano"] == ano, "semana"].max())
    ultimo = brote[(brote["ano"] == ano) & (brote["semana"] == semana)].set_index("cod")
    corte = week_start_date(ano, semana) + timedelta(days=6)
    # los departamentos se muestran en la misma semana que los municipios
    actual = departamentos[
        (departamentos["ano"] == ano) & (departamentos["semana"] == semana)
    ].set_index("entidad")

    territorios = []
    for t in geo["territorios"]:
        fila = actual.loc[t["nombre"]] if t["nombre"] in actual.index else None
        territorios.append(
            {
                **t,
                "p": None if fila is None else float(fila["probabilidad"]),
                "casos_recientes": None if fila is None else int(fila["casos_recientes"]),
                "limite": None if fila is None else float(fila["limite"]),
                "casos_despues": None if fila is None else int(fila["casos_proximas_4"]),
                "brote": None if fila is None else bool(fila["brote"]),
            }
        )
    nombres = pd.read_csv(paths.raw / "municipios" / "divipola.csv", dtype=str).set_index(
        "cod_mpio"
    )["nom_mpio"]
    municipios = [
        {
            **m,
            "nombre": str(nombres.get(m["cod"], m["cod"])).title(),
            "p": float(ultimo.at[m["cod"], "probabilidad"]) if m["cod"] in ultimo.index else None,
        }
        for m in geo["municipios"]
    ]
    desde, hasta = (fecha(corte + timedelta(days=dias)) for dias in (1, 28))
    datos = {
        "ancho": geo["ancho"],
        "alto": geo["alto"],
        "territorios": territorios,
        "municipios": municipios,
        "inicial": INICIAL,
        "horizonte_dep": f"Departamental · del {desde} al {hasta}",
        "horizonte_mun": f"Municipal · del {desde} al {hasta}",
        "nota_sin_dep": "Bogotá no tiene población en riesgo de dengue y no se evalúa.",
    }
    resumen = {"desde": desde, "hasta": hasta, "corte": fecha(corte)}
    return PLANTILLA.read_text(encoding="utf-8").replace(
        "__DATOS__", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    ), resumen


pagina, resumen = preparar(tuple(ruta.stat().st_mtime for ruta in archivos.values()))
st.info(
    f"Son predicciones de **{resumen['corte'][-4:]}**, no de hoy: lo que el modelo habría "
    f"avisado el {resumen['corte']} y, en la ficha, lo que pasó después."
)
st.markdown(
    f"Toca tu departamento en el mapa. El color muestra qué tan probable era un brote entre el "
    f"**{resumen['desde']}** y el **{resumen['hasta']}**."
)
components.html(pagina, height=1380, scrolling=True)
st.caption(
    "Contornos: geoBoundaries (DANE, 2020), CC BY 4.0. San Andrés y Providencia no aparecen en "
    "el mapa."
)

st.subheader("Qué hacer en casa")
cuidar, consultar = st.columns(2, gap="medium")
cuidar.markdown(
    "- Una vez por semana, vacía, lava y tapa tanques, baldes y floreros.\n"
    "- No dejes llantas, botellas ni tapas donde se acumule agua de lluvia.\n"
    "- Usa toldillo y repelente, sobre todo al amanecer y al atardecer."
)
consultar.error(
    "**Ve a urgencias** si alguien con fiebre tiene dolor fuerte en el abdomen, vómito que no "
    "para, sangrado de encías o nariz, o mucho decaimiento. Con fiebre, no tomes ibuprofeno ni "
    "aspirina sin indicación médica."
)
