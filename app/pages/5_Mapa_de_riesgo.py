"""Riesgo en mi zona: mapa por departamento con ficha de sus municipios, la misma semana."""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from dengue_ruta import vista_mapa as vista
from dengue_ruta.config import Paths
from dengue_ruta.models.actual import DEPARTAMENTOS, DISTRITOS
from dengue_ruta.vista_mapa import fecha
from dengue_ruta.weeks import week_start_date

PLANTILLA = Path(__file__).resolve().parents[1] / "mapa_ficha.html"
INICIAL = "Valle del Cauca"
FOLLETO_EMBED = "https://www.canva.com/design/DAHc1AKDkZQ/Di3c481lUcwLVONuEO1SSA/view?embed"
FOLLETO_SITIO = "https://kangaroo-5sbwv4.my.canva.site/"
ALTO = 1900  # mapa, ficha y municipios en un solo bloque

st.title("Riesgo de dengue en tu zona")

paths = Paths()
archivos = {
    "dep": paths.gold / "departamento" / "probabilidades_departamento.csv",
    "mun": paths.gold / "brote" / "probabilidades_brote.csv",
    "mapa": paths.gold / "mapa" / "mapa_ligero.json",
}
faltan = [str(ruta.relative_to(paths.root)) for ruta in archivos.values() if not ruta.is_file()]
if faltan:
    st.info("Faltan archivos: " + ", ".join(faltan))
    st.stop()


@st.cache_data
def cargar(version: tuple[float, ...]) -> tuple[pd.DataFrame, pd.DataFrame, dict, pd.Series]:
    dep = pd.read_csv(archivos["dep"], dtype={"cod": str})
    mun = pd.read_csv(archivos["mun"], dtype={"cod": str})
    geo = json.loads(archivos["mapa"].read_text(encoding="utf-8"))
    nombres = pd.read_csv(paths.raw / "municipios" / "divipola.csv", dtype=str).set_index(
        "cod_mpio"
    )["nom_mpio"]
    return dep, mun, geo, nombres


def preparar(
    dep: pd.DataFrame,
    mun: pd.DataFrame,
    geo: dict,
    nombres: pd.Series,
    corte: date,
    revelar: bool,
) -> str:
    """Página del mapa con una sola semana para departamentos y municipios."""
    por_dep = dep.set_index("territorio")
    por_mun = mun.set_index("cod")
    incluye: dict[str, list[dict]] = {}
    for cod, distrito in DISTRITOS.items():  # los distritos cuentan dentro de su departamento
        if cod in por_mun.index:
            fila = por_mun.loc[cod]
            incluye.setdefault(DEPARTAMENTOS[cod[:2]], []).append(
                {
                    "nombre": distrito,
                    "p": float(fila["probabilidad"]),
                    "casos_recientes": int(fila["casos_ultimas_4"]),
                }
            )
    territorios = []
    for t in geo["territorios"]:
        fila = por_dep.loc[t["nombre"]] if t["nombre"] in por_dep.index else None
        territorios.append(
            {
                **t,
                "distrito": t["nombre"] == "Bogotá D.C.",
                "incluye": incluye.get(t["nombre"], []),
                "p": None if fila is None else float(fila["probabilidad"]),
                "casos_recientes": None if fila is None else int(fila["casos_ultimas_4"]),
                "limite": None if fila is None else float(fila["limite_ahora"]),
                "en_brote": None if fila is None else bool(fila["en_brote_hoy"]),
                "despues": None
                if fila is None or not revelar
                else {"casos": int(fila["casos_proximas_4"]), "brote": bool(fila["brote"])},
            }
        )
    municipios = [
        {
            **m,
            "nombre": str(nombres.get(m["cod"], m.get("nombre", m["cod"]))).title(),
            "p": float(por_mun.at[m["cod"], "probabilidad"]) if m["cod"] in por_mun.index else None,
        }
        for m in geo["municipios"]
    ]
    aviso = f"del {fecha(corte + timedelta(days=1))} al {fecha(corte + timedelta(days=28))}"
    datos = {
        "ancho": geo["ancho"],
        "alto": geo["alto"],
        "territorios": territorios,
        "municipios": municipios,
        "recuadro": geo.get("recuadro"),  # San Andrés y Providencia, fuera de escala
        "inicial": INICIAL,
        "horizonte_dep": f"Departamental · {aviso}",
        "horizonte_mun": f"Municipal · {aviso}",
        "nota_sin_dep": (
            "Bogotá D.C. tuvo muy pocos casos para evaluarla: casi no tiene población en riesgo "
            "de dengue."
        ),
    }
    return PLANTILLA.read_text(encoding="utf-8").replace(
        "__DATOS__", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    )


dep, mun, geo, nombres = cargar(
    tuple(ruta.stat().st_mtime for ruta in (*archivos.values(), PLANTILLA))
)
st.info(vista.AVISO_DATOS)
a, b = st.columns([3, 2])
semanas = sorted({(int(x), int(s)) for x, s in zip(dep["ano"], dep["semana"], strict=True)})
ano, semana = vista.elegir_semana(semanas, a)
revelar = vista.interruptor_revelar(b)
corte = week_start_date(ano, semana) + timedelta(days=6)


def de_la_semana(tabla: pd.DataFrame) -> pd.DataFrame:
    return tabla[(tabla["ano"] == ano) & (tabla["semana"] == semana)]


pagina = preparar(de_la_semana(dep), de_la_semana(mun), geo, nombres, corte, revelar)
st.markdown(
    f"Toca tu departamento en el mapa. El color muestra qué tan probable era un brote entre el "
    f"**{fecha(corte + timedelta(days=1))}** y el **{fecha(corte + timedelta(days=28))}**, con "
    f"los casos reportados hasta el **{fecha(corte)}**."
)
if hasattr(st, "iframe"):  # Streamlit reciente: el bloque mide su propia altura
    st.iframe(pagina, height="content")
else:
    components.html(pagina, height=ALTO, scrolling=True)
st.caption(
    "Contornos: geoBoundaries (DANE, 2020), CC BY 4.0. San Andrés y Providencia van en el recuadro "
    "de abajo a la izquierda, ampliadas y fuera de escala."
)

st.subheader("Folleto de GeoVital: Dengue bajo control")
components.html(  # diseño cuadrado de Canva: ancho completo hasta 720 px de alto
    f"""<div style="width:min(100%,720px);aspect-ratio:1/1;margin:4px auto 12px;
    border-radius:8px;overflow:hidden;box-shadow:0 2px 8px 0 rgba(63,69,81,.16)">
    <iframe loading="lazy" src="{FOLLETO_EMBED}" title="Folleto de GeoVital Dengue bajo control"
    style="width:100%;height:100%;border:none" allowfullscreen allow="fullscreen"></iframe>
    </div>""",
    height=740,
)
st.link_button(
    "Abrir el folleto de GeoVital en otra pestaña",
    FOLLETO_SITIO,
    icon=":material/open_in_new:",
)
st.caption(
    "Folleto diseñado por Valeria Calvache Ramirez y David Santiago Galvez Muñoz, del equipo, "
    "en Canva."
)

st.error(
    "**Ve a urgencias** si alguien con fiebre tiene dolor fuerte en el abdomen, vómito que no "
    "para, sangrado de encías o nariz, o mucho decaimiento. Con fiebre, no tomes ibuprofeno ni "
    "aspirina sin indicación médica."
)
