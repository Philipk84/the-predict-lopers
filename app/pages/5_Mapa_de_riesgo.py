"""Riesgo en mi zona: mapa por departamento con ficha de sus municipios."""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from dengue_ruta.config import Paths
from dengue_ruta.models.actual import DISTRITOS
from dengue_ruta.vista_mapa import fecha
from dengue_ruta.weeks import week_start_date

PLANTILLA = Path(__file__).resolve().parents[1] / "mapa_ficha.html"
INICIAL = "Valle del Cauca"

st.title("Riesgo de dengue en tu zona")

paths = Paths()
archivos = {
    "actual": paths.gold / "actual" / "probabilidades_actual.csv",
    "metricas": paths.gold / "actual" / "metricas_actual.json",
    "brote": paths.gold / "brote" / "probabilidades_brote.csv",
    "mapa": paths.gold / "mapa" / "mapa_ligero.json",
}
faltan = [str(ruta.relative_to(paths.root)) for ruta in archivos.values() if not ruta.is_file()]
if faltan:
    st.info("Faltan archivos: " + ", ".join(faltan))
    st.stop()


@st.cache_data
def preparar(version: tuple[float, ...]) -> tuple[str, dict]:
    actual = pd.read_csv(archivos["actual"]).set_index("entidad")
    metricas = json.loads(archivos["metricas"].read_text(encoding="utf-8"))
    brote = pd.read_csv(archivos["brote"], dtype={"cod": str})
    geo = json.loads(archivos["mapa"].read_text(encoding="utf-8"))

    ano = int(brote["ano"].max())  # último aviso municipal disponible
    semana = int(brote.loc[brote["ano"] == ano, "semana"].max())
    ultimo = brote[(brote["ano"] == ano) & (brote["semana"] == semana)].set_index("cod")
    corte = week_start_date(ano, semana) + timedelta(days=6)

    distritos = set(DISTRITOS.values())
    territorios = []
    for t in geo["territorios"]:
        fila = actual.loc[t["nombre"]] if t["nombre"] in actual.index else None
        territorios.append(
            {
                **t,
                "distrito": t["nombre"] in distritos,
                "p": None if fila is None else float(fila["probabilidad"]),
                "casos_recientes": None if fila is None else int(fila["casos_recientes"]),
                "limite": None if fila is None else float(fila["limite"]),
                "situacion_ins": None if fila is None else str(fila["situacion_ins"]),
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
    desde, hasta = (fecha(date.fromisoformat(metricas[k])) for k in ("aviso_desde", "aviso_hasta"))
    datos = {
        "ancho": geo["ancho"],
        "alto": geo["alto"],
        "territorios": territorios,
        "municipios": municipios,
        "inicial": INICIAL,
        "horizonte_dep": f"Departamental · del {desde} al {hasta}",
        "horizonte_mun": f"Último aviso municipal: {fecha(corte)}",
        "nota_sin_dep": "Bogotá no tiene población en riesgo de dengue y no está en el boletín.",
    }
    resumen = {"desde": desde, "hasta": hasta, "corte": fecha(corte)}
    return PLANTILLA.read_text(encoding="utf-8").replace(
        "__DATOS__", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    ), resumen


pagina, resumen = preparar(tuple(ruta.stat().st_mtime for ruta in archivos.values()))
st.markdown(
    f"Toca tu departamento en el mapa. El color muestra qué tan probable es un brote entre el "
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
