"""Mapa de probabilidad de brote de dengue por municipio (evaluación retrospectiva)."""

import json
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st

from dengue_ruta import sesion
from dengue_ruta.config import Paths
from dengue_ruta.vista_mapa import (
    NIVELES,
    SIN_DATO,
    capas_nombres,
    fecha,
    leer_contornos,
    leer_nombres,
    leyenda,
    rgb,
)
from dengue_ruta.weeks import week_start_date

PRIMEROS = 50
AVISO = 0.5  # desde esta probabilidad se considera avisado
#: (avisado, hubo brote) -> etiqueta, color. Distintos a los de probabilidad, para no confundir.
RESULTADOS = {
    (True, True): ("Avisado y hubo brote", "#075E59"),
    (True, False): ("Avisado y no hubo", "#7FB7AE"),
    (False, True): ("Hubo brote sin aviso", "#6B3FB5"),
    (False, False): ("Sin aviso y sin brote", "#D9D2BF"),
}


sesion.exigir()
st.title("Historial por municipio")
st.caption(
    "Elige una semana de 2023 o 2024 y mira qué municipios habría marcado el modelo. Luego "
    "activa «Mostrar lo que pasó después» para comparar con lo que de verdad ocurrió."
)

carpeta = Paths().gold / "brote"
if not (carpeta / "probabilidades_brote.csv").is_file():
    st.info("Faltan las probabilidades. Ejecute: python -m dengue_ruta.models.brote")
    st.stop()


@st.cache_data
def cargar(ruta: str, version: float) -> pd.DataFrame:
    return pd.read_csv(ruta, dtype={"cod": str})


@st.cache_data
def cargar_contornos(ruta: str, version: float) -> list[dict]:
    return leer_contornos(ruta)


contornos = carpeta / "municipios.geojson"
if not contornos.is_file():
    st.info("Faltan los contornos. Ejecute: python -m dengue_ruta.datos.mapa")
    st.stop()
formas = cargar_contornos(str(contornos), contornos.stat().st_mtime)
archivo = carpeta / "probabilidades_brote.csv"
datos = cargar(str(archivo), archivo.stat().st_mtime)
metricas = json.loads((carpeta / "metricas_brote.json").read_text(encoding="utf-8"))

st.info("Son datos de 2023 y 2024. No describen la situación de hoy.")

a, b, c = st.columns([1, 3, 2])
ano = a.selectbox("Año", sorted(datos["ano"].unique()), index=1)
semanas = sorted(datos.loc[datos["ano"] == ano, "semana"].unique())
semana = b.select_slider(
    "Fecha del aviso",
    options=semanas,
    value=semanas[9],
    format_func=lambda s: fecha(week_start_date(int(ano), int(s)) + timedelta(days=6)),
)
departamento = c.selectbox("Departamento", ["Todos", *sorted(datos["departamento"].unique())])
d, e = st.columns(2)
solo_nuevos = d.toggle("Solo municipios que aún no están en brote", key="nuevos")
revelar = e.toggle("Mostrar lo que pasó después", key="revelar")

corte = week_start_date(int(ano), int(semana)) + timedelta(days=6)  # sábado de esa semana
st.caption(
    f"Con datos hasta el **{fecha(corte)}**, avisa del "
    f"**{fecha(corte + timedelta(days=1))}** al **{fecha(corte + timedelta(days=28))}**."
)

vista = datos[(datos["ano"] == ano) & (datos["semana"] == semana)]
if departamento != "Todos":
    vista = vista[vista["departamento"] == departamento]
if solo_nuevos:
    vista = vista[vista["en_brote_hoy"] == 0]
if vista.empty:
    st.info("No hay municipios evaluados con estos filtros.")
    st.stop()
vista = vista.sort_values(["probabilidad", "casos_ultimas_4"], ascending=False).reset_index(
    drop=True
)

primeros = vista.head(PRIMEROS)
x, y, z = st.columns(3)
x.metric("Municipios evaluados", len(vista))
y.metric("Con probabilidad de 50 % o más", int((vista["probabilidad"] >= 0.5).sum()))
if revelar:
    z.metric(
        f"Aciertos en los {len(primeros)} primeros",
        f"{int(primeros['brote'].sum())} de {len(primeros)}",
        help="Cuántos de los marcados con más probabilidad sí tuvieron brote después.",
    )
else:
    z.metric("Ya en brote esa semana", int(vista["en_brote_hoy"].sum()))

if revelar:  # el color pasa a mostrar si el aviso se cumplió
    estados = [
        RESULTADOS[(p >= AVISO, bool(brote))]
        for p, brote in zip(vista["probabilidad"], vista["brote"], strict=True)
    ]
    colores = [rgb(color) for _, color in estados]
    despues = [texto for texto, _ in estados]
    claves = list(RESULTADOS.values())
else:
    nivel = np.searchsorted([desde for desde, _, _ in NIVELES], vista["probabilidad"], "right") - 1
    colores = [rgb(NIVELES[i][2]) for i in nivel]
    despues = [""] * len(vista)
    claves = [(texto, color) for _, texto, color in NIVELES]
#: código -> (color, texto del cuadro emergente)
pintura = {
    fila.cod: (
        color,
        f"Probabilidad: {fila.probabilidad:.0%}\nCasos últimas 4 semanas: {fila.casos_ultimas_4}"
        + (f"\nDespués: {texto}" if revelar else ""),
    )
    for fila, color, texto in zip(vista.itertuples(), colores, despues, strict=True)
}
gris = (rgb(SIN_DATO), "Sin evaluar o fuera del filtro")
dibujo = []
for forma in formas:
    propiedades = forma["properties"]
    if departamento != "Todos" and propiedades["departamento"] != departamento:
        continue
    color, detalle = pintura.get(propiedades["cod"], gris)
    datos_forma = {**propiedades, "color": [*color, 215], "detalle": detalle}
    # repetidos arriba para que el cuadro emergente los encuentre en el objeto o en properties
    dibujo.append({**forma, **datos_forma, "properties": datos_forma})

capa = pdk.Layer(
    "GeoJsonLayer",
    {"type": "FeatureCollection", "features": dibujo},
    get_fill_color="properties.color",
    get_line_color=[255, 255, 255],
    line_width_min_pixels=0.6,
    stroked=True,
    filled=True,
    pickable=True,
    auto_highlight=True,
)

if departamento == "Todos":
    camara = pdk.ViewState(latitude=4.4, longitude=-72.9, zoom=4.7)
else:
    camara = pdk.ViewState(latitude=vista["lat"].mean(), longitude=vista["lon"].mean(), zoom=6.8)

rotulos = leer_nombres(str(Paths().raw / "municipios" / "divipola.csv"))
if departamento != "Todos":
    rotulos = rotulos[rotulos["departamento"] == departamento]

titulo = "Aviso (50 % o más) frente a lo que pasó" if revelar else "Probabilidad de brote"
claves_mapa = leyenda([*claves, ("Sin evaluar", SIN_DATO)])
st.markdown(f"**{titulo}:** {claves_mapa}", unsafe_allow_html=True)
st.pydeck_chart(
    pdk.Deck(
        layers=[capa, *capas_nombres(rotulos)],
        initial_view_state=camara,
        map_style=pdk.map_styles.CARTO_LIGHT,  # fondo claro: se leen los tonos oscuros
        tooltip={"text": "{nombre} ({departamento})\n{detalle}"},
    ),
    height=620,
)
st.caption(
    "En gris: municipios con menos de 20 casos en el último año o fuera del filtro. El gris no "
    "significa que no haya riesgo. Nuevo Belén de Bajirá (Chocó) no tiene contorno y solo "
    "aparece en las tablas. Contornos: geoBoundaries (DANE, 2020), CC BY 4.0."
)

st.subheader("Por dónde empezar")
tabla = primeros.assign(
    Probabilidad=primeros["probabilidad"] * 100,
    **{"En brote hoy": np.where(primeros["en_brote_hoy"] == 1, "Sí", "No")},
).rename(
    columns={
        "nombre": "Municipio",
        "departamento": "Departamento",
        "casos_ultimas_4": "Casos últimas 4 semanas",
    }
)
columnas = ["Municipio", "Departamento", "Probabilidad", "Casos últimas 4 semanas", "En brote hoy"]
if revelar:
    tabla["Casos 4 semanas después"] = tabla["casos_proximas_4"]
    tabla["Hubo brote"] = np.where(tabla["brote"] == 1, "Sí", "No")
    columnas += ["Casos 4 semanas después", "Hubo brote"]
st.dataframe(
    tabla[columnas],
    hide_index=True,
    column_config={"Probabilidad": st.column_config.NumberColumn(format="%.0f %%")},
)

st.subheader("Detalle de un municipio")
nombres = dict(zip(vista["cod"], vista["nombre"] + " (" + vista["departamento"] + ")", strict=True))
cod = st.selectbox("Municipio", list(nombres), format_func=nombres.get)
fila = vista[vista["cod"] == cod].iloc[0]
probabilidad = fila["probabilidad"]
if probabilidad >= 0.5:
    st.error(
        f"Probabilidad {probabilidad:.0%}. Para revisar según el protocolo local: control de "
        "criaderos en las zonas con casos, aviso a las IPS y mensaje de señales de alarma."
    )
elif probabilidad >= 0.25:
    st.warning(
        f"Probabilidad {probabilidad:.0%}. Seguimiento semanal y recordar a la comunidad "
        "eliminar el agua estancada."
    )
else:
    st.info(f"Probabilidad {probabilidad:.0%}. Vigilancia habitual.")

historia = datos[(datos["cod"] == cod) & (datos["ano"] == ano)]
historia = historia.set_index(
    pd.DatetimeIndex(
        [week_start_date(int(ano), int(s)) + timedelta(days=6) for s in historia["semana"]],
        name="Fecha del aviso",
    )
)
st.caption(f"{nombres[cod]} en {ano}: probabilidad que dio el modelo en cada fecha (%)")
st.line_chart(historia["probabilidad"] * 100, height=200, color="#CD3939")
st.caption("Casos de las 4 semanas siguientes frente al límite de lo esperado")
st.line_chart(
    historia[["casos_proximas_4", "limite"]].rename(
        columns={"casos_proximas_4": "Casos", "limite": "Límite esperado"}
    ),
    height=200,
    color=["#075E59", "#8A9693"],
)

with st.expander("Qué tan bien funciona y dónde falla"):
    prueba = {fila["modelo"]: fila for fila in metricas["prueba_2023_2024"]}
    modelo = prueba[metricas["elegido"]]
    regla = prueba["cerca_del_limite"]
    st.markdown(
        f"En la prueba 2023-2024, de cada 50 municipios marcados tuvieron brote "
        f"**{modelo['aciertos_top50'] * 50:.0f}** con el modelo y "
        f"**{regla['aciertos_top50'] * 50:.0f}** con una regla simple "
        f"(«ya está cerca del límite»). Entre municipios que aún no estaban en brote: "
        f"**{modelo['nuevos_aciertos_top50'] * 50:.0f}** frente a "
        f"**{regla['nuevos_aciertos_top50'] * 50:.0f}**.\n\n"
        "- Los brotes que apenas empiezan son los más difíciles: muchos de esos avisos no se "
        "cumplen.\n"
        "- 2023 y 2024 fueron años de mucho dengue; en un año tranquilo habrá menos aciertos.\n"
        "- «Brote» es una definición de este proyecto, no la clasificación oficial del INS.\n"
        "- No usa población ni clima.\n"
        "- Supone que los casos llegan sin retraso; en la práctica los reportes tardan."
    )
    st.dataframe(pd.DataFrame(metricas["prueba_2023_2024"]).set_index("modelo"))
