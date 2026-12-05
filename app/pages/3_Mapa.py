"""Mapa de probabilidad de brote de dengue por municipio (evaluación retrospectiva)."""

import json
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from dengue_ruta import sesion
from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as fuente
from dengue_ruta.models.departamento import serie_filas
from dengue_ruta.vista_mapa import (
    AVISO,
    AVISO_DATOS,
    GEOMETRIA,
    LEYENDA_CASOS,
    NIVELES,
    RESULTADOS,
    SIN_DATO,
    SIN_REVELAR,
    aciertos,
    color_texto,
    elegir_semana,
    fecha,
    geometria_ligera,
    grafico_casos,
    interruptor_revelar,
    leer_nombres,
    mapa_html,
)
from dengue_ruta.weeks import week_start_date

PRIMEROS = 50


sesion.exigir()
st.title("Aviso de brote por municipio")
st.caption(
    "Elige una semana de 2023 a 2025 y mira qué municipios habría marcado el modelo. Luego "
    "activa «Mostrar lo que pasó después» para comparar con lo que de verdad ocurrió."
)

carpeta = Paths().gold / "brote"
if not (carpeta / "probabilidades_brote.csv").is_file():
    st.info("Faltan las probabilidades. Ejecute: python -m dengue_ruta.models.brote")
    st.stop()


@st.cache_data
def cargar(ruta: str, version: float) -> pd.DataFrame:
    return pd.read_csv(ruta, dtype={"cod": str})


@st.cache_resource(show_spinner="Cargando los casos semanales por municipio...")
def casos_semanales() -> tuple[fuente.Series, dict[str, int]]:
    """Casos semanales de todos los municipios, leídos una sola vez (unos 1,3 s)."""
    series, _ = fuente.load(Paths().raw, fuente.ANO_MAPA)
    return series, {c: i for i, c in enumerate(series.municipios["cod"])}


@st.cache_data(max_entries=64)
def serie_municipio(cod: str) -> pd.DataFrame:
    """Casos de 4 semanas y su límite para un municipio, calculados al momento.

    Es el mismo cálculo que ``serie_departamento.csv``, con una sola fila: no hace falta
    guardar la serie de los más de mil municipios.
    """
    series, fila = casos_semanales()
    i = fila[cod]
    return serie_filas(series.casos[i : i + 1], [cod], [cod], series.semanas)


if not GEOMETRIA.is_file():
    st.info("Faltan los contornos. Ejecute: python -m dengue_ruta.datos.mapa_ligero")
    st.stop()
archivo = carpeta / "probabilidades_brote.csv"
datos = cargar(str(archivo), archivo.stat().st_mtime)
metricas = json.loads((carpeta / "metricas_brote.json").read_text(encoding="utf-8"))

st.info(AVISO_DATOS)

b, c = st.columns([3, 2])
semanas = sorted({(int(a), int(s)) for a, s in zip(datos["ano"], datos["semana"], strict=True)})
ano, semana = elegir_semana(semanas, b)
departamento = c.selectbox("Departamento", ["Todos", *sorted(datos["departamento"].unique())])
d, e = st.columns(2)
solo_nuevos = d.toggle("Solo municipios que aún no están en brote", key="nuevos")
revelar = interruptor_revelar(e)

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
    ok = aciertos(vista["probabilidad"], vista["brote"])
    z.metric(
        f"Aciertos en los {len(primeros)} primeros",
        f"{int(primeros['brote'].sum())} de {len(primeros)}",
        help="Cuántos de los marcados con más probabilidad sí tuvieron brote después.",
    )
    st.markdown(
        f"**Esa semana** (aviso = 50 % o más, la misma regla que en la página por departamento): "
        f"se cumplieron **{ok['avisos_cumplidos']} de {ok['avisos']}** avisos y se avisaron "
        f"**{ok['brotes_avisados']} de {ok['brotes']}** brotes. Municipios acertados: "
        f"**{ok['acertados']} de {ok['total']}**."
    )
else:
    z.metric("Ya en brote esa semana", int(vista["en_brote_hoy"].sum()))

if revelar:  # el color pasa a mostrar si el aviso se cumplió
    estados = [
        RESULTADOS[(p >= AVISO, bool(brote))]
        for p, brote in zip(vista["probabilidad"], vista["brote"], strict=True)
    ]
    colores = [color for _, color in estados]
    despues = [texto for texto, _ in estados]
    claves = list(RESULTADOS.values())
else:
    nivel = np.searchsorted([desde for desde, _, _ in NIVELES], vista["probabilidad"], "right") - 1
    colores = [NIVELES[i][2] for i in nivel]
    despues = [""] * len(vista)
    claves = [(texto, color) for _, texto, color in NIVELES]
#: código -> (color, texto del cuadro emergente)
pintura = {
    fila.cod: (
        color,
        f"{fila.nombre.title()} ({fila.departamento.title()})\n"
        f"Probabilidad: {fila.probabilidad:.0%}\n"
        f"Casos últimas 4 semanas: {fila.casos_ultimas_4}"
        + (f"\nDespués: {texto}" if revelar else ""),
    )
    for fila, color, texto in zip(vista.itertuples(), colores, despues, strict=True)
}
geo = geometria_ligera(GEOMETRIA.stat().st_mtime)
prefijo = None
if departamento != "Todos":  # el departamento se reconoce por los dos primeros dígitos del código
    prefijo = datos.loc[datos["departamento"] == departamento, "cod"].iloc[0][:2]
nombres_mpio = leer_nombres(str(Paths().raw / "municipios" / "divipola.csv")).set_index("cod")
vista_prob = dict(zip(vista["cod"], vista["probabilidad"], strict=True))
piezas = []
for municipio in geo["municipios"]:
    cod = municipio["cod"]
    if prefijo and cod[:2] != prefijo:
        continue
    nombre = str(nombres_mpio["texto"].get(cod, cod))
    color, detalle = pintura.get(cod, (SIN_DATO, f"{nombre}\nSin evaluar o fuera del filtro"))
    piezas.append(
        {
            "d": municipio["d"],
            "c": color,
            "t": detalle,
            "n": nombre,
            "x": municipio["x"],
            "y": municipio["y"],
            "o": float(vista_prob.get(cod, -1)),
        }
    )

titulo = "Aviso (50 % o más) frente a lo que pasó" if revelar else "Probabilidad de brote"
components.html(
    mapa_html(
        piezas,
        [(color, texto) for texto, color in [*claves, ("Sin evaluar", SIN_DATO)]],
        titulo=titulo,
        explicacion=(
            "Pasa el cursor sobre un municipio para ver su probabilidad y sus casos. "
            + (
                "Los colores comparan el aviso con lo que ocurrió en las 4 semanas siguientes."
                if revelar
                else "Elige un departamento arriba para acercarte y ver los nombres."
            )
        ),
        badge=f"Municipal · aviso del {fecha(corte)} para las 4 semanas siguientes",
        tipo="mun",
        geo=geo,
        zoom=prefijo is not None,
        etiquetas=prefijo is not None,
        alto=640,
    ),
    height=830,
    scrolling=False,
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
etiqueta = st.selectbox("Municipio", list(nombres.values()), key="grafico_municipio")
cod = {texto: c for c, texto in nombres.items()}[etiqueta]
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
st.markdown(f"**Casos semanales y avisos: {nombres[cod]}**")
st.altair_chart(
    grafico_casos(
        serie_municipio(cod), ano, semana, f"aviso: {probabilidad:.0%}",
        color_texto(probabilidad), revelar,
    ),  # fmt: skip
    use_container_width=True,
)
st.caption(LEYENDA_CASOS)
if not revelar:
    st.caption(SIN_REVELAR)
st.caption(f"{nombres[cod]} en {ano}: probabilidad que dio el modelo en cada fecha (%)")
st.line_chart(historia["probabilidad"] * 100, height=200, color="#CD3939")

with st.expander("Qué tan bien funciona y dónde falla"):
    prueba = {fila["modelo"]: fila for fila in metricas["prueba_2023_2024"]}
    modelo = prueba[metricas["elegido"]]
    regla = prueba["cerca_del_limite"]
    extra = {fila["modelo"]: fila for fila in metricas["prueba_2025"]}
    st.markdown(
        f"En la prueba 2023-2024, de cada 50 municipios marcados tuvieron brote "
        f"**{modelo['aciertos_top50'] * 50:.0f}** con el modelo y "
        f"**{regla['aciertos_top50'] * 50:.0f}** con una regla simple "
        f"(«ya está cerca del límite»). Entre municipios que aún no estaban en brote: "
        f"**{modelo['nuevos_aciertos_top50'] * 50:.0f}** frente a "
        f"**{regla['nuevos_aciertos_top50'] * 50:.0f}**.\n\n"
        "- Los brotes que apenas empiezan son los más difíciles: muchos de esos avisos no se "
        "cumplen.\n"
        "- 2023 y 2024 fueron años de mucho dengue. En 2025, más tranquilo y sin usarlo para "
        "entrenar ni elegir, de cada 50 marcados tuvieron brote "
        f"**{extra[metricas['elegido']]['aciertos_top50'] * 50:.0f}** frente a "
        f"**{extra['cerca_del_limite']['aciertos_top50'] * 50:.0f}** con la regla simple.\n"
        "- «Brote» es una definición de este proyecto, no la clasificación oficial del INS.\n"
        "- No usa población ni clima.\n"
        "- Supone que los casos llegan sin retraso; en la práctica los reportes tardan."
    )
    st.dataframe(pd.DataFrame(metricas["prueba_2023_2024"]).set_index("modelo"))
