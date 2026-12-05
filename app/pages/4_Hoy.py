"""Aviso actual de brote por departamento y distrito, con el boletín del INS."""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pandas as pd
import pydeck as pdk
import streamlit as st

from dengue_ruta import sesion
from dengue_ruta import vista_mapa as vista
from dengue_ruta.config import Paths
from dengue_ruta.models.actual import territory

sesion.exigir()
st.title("Brotes de dengue: próximas 4 semanas")

paths = Paths()
carpeta = paths.gold / "actual"
if not (carpeta / "probabilidades_actual.csv").is_file():
    st.info("Falta el aviso actual. Ejecute: python -m dengue_ruta.models.actual")
    st.stop()

datos = pd.read_csv(carpeta / "probabilidades_actual.csv")
metricas = json.loads((carpeta / "metricas_actual.json").read_text(encoding="utf-8"))
corte, desde, hasta = (
    vista.fecha(date.fromisoformat(metricas[k]))
    for k in ("datos_hasta", "aviso_desde", "aviso_hasta")
)

st.markdown(
    f"Probabilidad de que cada **departamento o distrito** supere lo esperado entre el "
    f"**{desde}** y el **{hasta}**. Usa el boletín del INS con casos hasta el **{corte}**."
)
st.warning(
    "Es una estimación por departamento: un departamento en rojo no significa que todos sus "
    "municipios lo estén. Las cifras de 2026 son preliminares."
)

a, b, c = st.columns(3)
a.metric("Con probabilidad de 50 % o más", int((datos["probabilidad"] >= 0.5).sum()))
b.metric("Territorios evaluados", len(datos))
c.metric("Casos en las últimas 4 semanas", f"{datos['casos_recientes'].sum():,}".replace(",", "."))


@st.cache_data
def contornos(ruta: str, version: float) -> list[dict]:
    return vista.leer_contornos(ruta)


ruta = paths.gold / "brote" / "municipios.geojson"
por_entidad = datos.set_index("entidad")
nombres = vista.leer_nombres(str(paths.raw / "municipios" / "divipola.csv"))

dibujo = []
for forma in contornos(str(ruta), ruta.stat().st_mtime):
    cod = forma["properties"]["cod"]
    entidad = territory(cod) if cod else None
    if entidad in por_entidad.index:
        fila = por_entidad.loc[entidad]
        color = vista.color_de(fila["probabilidad"])
        detalle = (
            f"{entidad}: {fila['probabilidad']:.0%}\n"
            f"Casos del departamento o distrito, 4 semanas: {fila['casos_recientes']}\n"
            f"Según el INS hoy: {fila['situacion_ins']}"
        )
    else:
        color, detalle = vista.SIN_DATO, "Sin población en riesgo o sin contorno"
    propiedades = {
        "nombre": forma["properties"]["nombre"],
        "color": [*vista.rgb(color), 215],
        "detalle": detalle,
    }
    dibujo.append({**forma, **propiedades, "properties": propiedades})

st.markdown(
    "**Probabilidad de brote:** "
    + vista.leyenda(
        [(texto, color) for _, texto, color in vista.NIVELES] + [("Sin dato", vista.SIN_DATO)]
    ),
    unsafe_allow_html=True,
)
st.pydeck_chart(
    pdk.Deck(
        layers=[
            pdk.Layer(
                "GeoJsonLayer",
                {"type": "FeatureCollection", "features": dibujo},
                get_fill_color="properties.color",
                get_line_color=[255, 255, 255, 90],
                line_width_min_pixels=0.3,
                stroked=True,
                filled=True,
                pickable=True,
                auto_highlight=True,
            ),
            *vista.capas_nombres(nombres),
        ],
        initial_view_state=pdk.ViewState(latitude=4.4, longitude=-72.9, zoom=4.7),
        map_style=pdk.map_styles.CARTO_LIGHT,
        tooltip={"text": "{nombre}\n{detalle}"},
    ),
    height=620,
)
st.caption(
    "Los municipios aparecen con el color de su departamento o distrito. Contornos: "
    "geoBoundaries (DANE, 2020), CC BY 4.0."
)

st.subheader("Departamentos y distritos, de mayor a menor probabilidad")
tabla = datos.assign(probabilidad=datos["probabilidad"] * 100).rename(
    columns={
        "entidad": "Departamento o distrito",
        "probabilidad": "Probabilidad",
        "casos_anteriores": "Casos 4 semanas anteriores",
        "casos_recientes": "Casos últimas 4 semanas",
        "limite": "Límite esperado",
        "situacion_ins": "Según el INS hoy",
    }
)
st.dataframe(
    tabla.drop(columns="en_brote_hoy"),
    hide_index=True,
    column_config={"Probabilidad": st.column_config.NumberColumn(format="%.0f %%")},
)

with st.expander("Cómo se calcula, qué tan bien funciona y dónde falla"):
    prueba = {fila["modelo"]: fila for fila in metricas["prueba_2023_2024"]}
    modelo, regla = prueba[metricas["elegido"]], prueba["cerca_del_limite"]
    validacion = json.loads(
        (carpeta / "metricas_validacion_2026.json").read_text(encoding="utf-8")
    )
    en_2026 = {f["alternativa"]: f for f in validacion["total"] if f["casos"] == "todos"}
    m26, s26 = en_2026[validacion["modelo"]], en_2026["cerca_del_limite"]
    st.markdown(
        f"- **Brote:** casos de 4 semanas por encima de lo esperado según 2020-2024, sin el año "
        f"más alto (no hay datos de 2025).\n"
        f"- **Prueba 2023-2024:** de los avisos del modelo se cumplió el "
        f"**{modelo['aciertos_de_los_avisos']:.0%}** y detectó el "
        f"**{modelo['brotes_detectados']:.0%}** de los brotes. Una regla simple: "
        f"{regla['aciertos_de_los_avisos']:.0%} y {regla['brotes_detectados']:.0%}.\n"
        f"- **La ventaja es pequeña** en esos años: hubo brote en el "
        f"{metricas['frecuencia_brote_prueba']:.0%} de los casos, y la regla simple ya acierta "
        f"mucho.\n"
        f"- **Con 2026** ({validacion['predicciones']} predicciones, boletines 39 y 43): se "
        f"cumplieron {m26['cumplidos']} de {m26['avisos']} avisos y se detectaron "
        f"{m26['cumplidos']} de {m26['brotes']} brotes. La regla simple: {s26['cumplidos']} de "
        f"{s26['avisos']} y {s26['cumplidos']} de {s26['brotes']}. **En 2026 el modelo no la "
        f"superó.** Las cifras del INS aún cambian.\n"
        f"- **Frente al INS:** la situación actual coincide en {metricas['coincide_con_ins']} de "
        f"{metricas['territorios']} territorios. «Según el INS hoy» describe la semana 46; no "
        "es un pronóstico.\n"
        "- No usa clima ni población (en municipios se probaron y no mejoraron). No se ha "
        "comprobado todavía lo que pase después del "
        f"{corte}."
    )
    st.dataframe(pd.DataFrame(metricas["prueba_2023_2024"]).set_index("modelo"))
