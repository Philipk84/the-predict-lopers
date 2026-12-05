"""Piezas compartidas por las páginas de mapa: colores, fechas, contornos y nombres."""

from __future__ import annotations

import json
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import pandas as pd
import pydeck as pdk

#: desde, etiqueta, color (salvia = baja, amarillo = media, terracota = alta)
NIVELES = (
    (0.00, "Baja (menos de 25 %)", "#B8D6CA"),
    (0.25, "Media (25 a 50 %)", "#F4C64F"),
    (0.50, "Alta (50 % o más)", "#CD3939"),
)
SIN_DATO = "#E4DCC8"  # sin evaluar no es lo mismo que riesgo bajo
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fecha(dia: date) -> str:
    return f"{dia.day} {MESES[dia.month - 1]} {dia.year}"


def rgb(color: str) -> list[int]:
    return [int(color[k : k + 2], 16) for k in (1, 3, 5)]


def color_de(probabilidad: float) -> str:
    return [color for desde, _, color in NIVELES if probabilidad >= desde][-1]


def leyenda(claves: list[tuple[str, str]]) -> str:
    """HTML de la leyenda a partir de pares (texto, color)."""
    return " &nbsp; ".join(
        f"<span style='color:{color};font-size:1.2em'>■</span> {texto}" for texto, color in claves
    )


def leer_contornos(ruta: str) -> list[dict]:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))["features"]


def leer_nombres(ruta: str) -> pd.DataFrame:
    tabla = pd.read_csv(ruta, dtype=str)
    return pd.DataFrame(
        {
            "texto": tabla["nom_mpio"].str.title(),
            "cod": tabla["cod_mpio"],
            "departamento": tabla["dpto"],
            "capital": tabla["cod_mpio"].str.endswith("001"),
            "lon": tabla["longitud"].str.replace(",", ".").astype(float),
            "lat": tabla["latitud"].str.replace(",", ".").astype(float),
        }
    )


def capas_nombres(nombres: pd.DataFrame) -> list[pdk.Layer]:
    """El tamaño va en metros: los nombres crecen (y aparecen) al acercar el mapa."""

    def capa(filas: pd.DataFrame, metros: int, minimo: int, maximo: int) -> pdk.Layer:
        return pdk.Layer(
            "TextLayer",
            filas,
            get_position="[lon, lat]",
            get_text="texto",
            get_size=metros,
            size_units=pdk.types.String("meters"),
            size_min_pixels=minimo,
            size_max_pixels=maximo,
            get_color=[15, 52, 49],
            font_family=pdk.types.String("'Nunito Sans', 'Segoe UI', Arial, sans-serif"),
            font_weight=600,
            font_settings={"sdf": True},
            outline_width=4,
            outline_color=[255, 255, 255],
            character_set=pdk.types.String("auto"),
        )

    return [
        capa(nombres[~nombres["capital"]], metros=5500, minimo=0, maximo=13),
        capa(nombres[nombres["capital"]], metros=14000, minimo=10, maximo=17),
    ]


AVISO = 0.5  # desde esta probabilidad se cuenta como aviso, en los dos niveles
#: (avisado, hubo brote) -> etiqueta, color. Distintos a los de probabilidad, para no confundir.
RESULTADOS = {
    (True, True): ("Avisado y hubo brote", "#075E59"),
    (True, False): ("Avisado y no hubo", "#7FB7AE"),
    (False, True): ("Hubo brote sin aviso", "#6B3FB5"),
    (False, False): ("Sin aviso y sin brote", "#D9D2BF"),
}
AVISO_DATOS = (
    "Los datos son de 2023 y 2024. Los datos abiertos de SIVIGILA (datos.gov.co) no tienen "
    "casos por municipio de 2025 ni de 2026, así que esto no describe la situación de hoy. "
    "Departamentos y municipios usan la misma fuente, la misma regla de brote y la misma semana."
)


def aciertos(probabilidad: pd.Series, brote: pd.Series) -> dict:
    """Avisos (desde ``AVISO``) que se cumplieron y brotes que tuvieron aviso."""
    aviso = probabilidad >= AVISO
    hubo = brote == 1
    return {
        "avisos": int(aviso.sum()),
        "avisos_cumplidos": int((aviso & hubo).sum()),
        "brotes": int(hubo.sum()),
        "brotes_avisados": int((aviso & hubo).sum()),
        "acertados": int((aviso == hubo).sum()),
        "total": len(brote),
    }


def _recordar(clave: str) -> None:
    import streamlit as st

    st.session_state["_" + clave] = st.session_state[clave]


def elegir_semana(semanas: list[tuple[int, int]], donde=None) -> tuple[int, int]:
    """Semana del aviso, la misma en todas las páginas. Empieza en la última disponible."""
    import streamlit as st

    from dengue_ruta.weeks import week_start_date

    # texto "AAAA-SS": una tupla haría que select_slider la tome como un rango
    opciones = [f"{a}-{s:02d}" for a, s in semanas]
    guardada = st.session_state.get("_semana_aviso")
    st.session_state["semana_aviso"] = guardada if guardada in opciones else opciones[-1]

    def texto(opcion: str) -> str:
        ano, semana = map(int, opcion.split("-"))
        return fecha(week_start_date(ano, semana) + timedelta(days=6))

    elegida = (donde or st).select_slider(
        "Fecha del aviso (semana de 2023 o 2024)",
        options=opciones,
        key="semana_aviso",
        on_change=_recordar,
        args=("semana_aviso",),
        format_func=texto,
    )
    ano, semana = map(int, elegida.split("-"))
    return ano, semana


def interruptor_revelar(donde=None) -> bool:
    """«Mostrar lo que pasó después», recordado entre páginas."""
    import streamlit as st

    st.session_state["revelar"] = bool(st.session_state.get("_revelar", False))
    return (donde or st).toggle(
        "Mostrar lo que pasó después", key="revelar", on_change=_recordar, args=("revelar",)
    )


PLANTILLA = Path(__file__).resolve().parents[2] / "app" / "mapa_simple.html"
GEOMETRIA = Path(__file__).resolve().parents[2] / "data" / "gold" / "mapa" / "mapa_ligero.json"


@lru_cache(maxsize=1)
def geometria_ligera(version: float = 0.0) -> dict:
    """Contornos proyectados (departamentos y distritos, municipios) de mapa_ligero.json."""
    return json.loads(GEOMETRIA.read_text(encoding="utf-8"))


def mapa_html(
    piezas: list[dict],
    leyenda_mapa: list[tuple[str, str]],
    *,
    titulo: str,
    explicacion: str,
    badge: str,
    tipo: str,
    geo: dict,
    zoom: bool = False,
    etiquetas: bool = False,
    alto: int = 640,
) -> str:
    """HTML del mapa en tarjeta. Cada pieza: d (trazo), c (color), t (texto), n y x, y, o."""
    datos = {
        "W": geo["ancho"],
        "H": geo["alto"],
        "items": piezas,
        "bordes": "" if zoom else "".join(t["d"] for t in geo["territorios"]),
        "recuadro": None if zoom else geo.get("recuadro"),  # San Andrés y Providencia
        "leyenda": leyenda_mapa,
        "titulo": titulo,
        "explicacion": explicacion,
        "badge": badge,
        "tipo": tipo,
        "zoom": zoom,
        "etiquetas": etiquetas,
        "fino": len(piezas) > 100,
    }
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (
        PLANTILLA.read_text(encoding="utf-8")
        .replace("__ALTO__", str(alto))
        .replace("__DATOS__", texto)
    )


MESES_JS = "['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']"
TINTA = "#0f3431"
GRIS_DESPUES = "#6F7C79"
LEYENDA_CASOS = (
    "**Línea negra:** casos de las últimas 4 semanas, semana a semana, hasta la fecha del "
    "aviso. **Franja verde claro:** el rango normal para esa época según los 5 años "
    "anteriores; la **raya punteada** es su límite. Si la línea pasa el límite, hay brote. "
    "**Raya vertical:** fecha del aviso, con la probabilidad que dio el modelo para las 4 "
    "semanas siguientes. **Punteada gris:** lo que de verdad pasó en esas 4 semanas "
    "(con «Mostrar lo que pasó después»); el círculo lleno marca que hubo brote y el vacío "
    "que no. El modelo da una probabilidad, no una cantidad de casos: por eso no se dibujan "
    "casos pronosticados."
)
SIN_REVELAR = "Activa «Mostrar lo que pasó después» para ver qué pasó en las 4 semanas siguientes."


def color_texto(probabilidad: float | None) -> str:
    """Color legible sobre fondo claro para el nivel de una probabilidad."""
    if probabilidad is None:
        return "#4d6663"
    return "#A82B2B" if probabilidad >= 0.5 else "#8A6400" if probabilidad >= 0.25 else "#075E59"


def grafico_casos(
    serie: pd.DataFrame,
    ano: int,
    semana: int,
    aviso: str,
    color_aviso: str,
    revelar: bool,
    semanas_antes: int = 52,
):
    """Casos de 4 semanas frente a su rango normal, con el aviso y lo que pasó después.

    ``serie``: filas de un territorio con ano, semana, casos_4 y limite_4 (la misma ventana y
    el mismo límite de la regla de brote). No dibuja casos pronosticados: el modelo da una
    probabilidad, no una cantidad.
    """
    import altair as alt

    from dengue_ruta.models.departamento import HORIZONTE_SEMANAS, hubo_brote
    from dengue_ruta.weeks import week_start_date

    s = serie.sort_values(["ano", "semana"]).reset_index(drop=True)
    s["fecha"] = pd.to_datetime(
        [
            week_start_date(int(a), int(w)) + timedelta(days=6)
            for a, w in zip(s["ano"], s["semana"], strict=True)
        ]
    )
    s["cero"] = 0
    i = int(s.index[(s["ano"] == ano) & (s["semana"] == semana)][0])
    fin = min(i + HORIZONTE_SEMANAS, len(s) - 1)
    ventana = s.iloc[max(0, i - semanas_antes) : fin + 1]
    antes, despues = s.iloc[max(0, i - semanas_antes) : i + 1], s.iloc[i : fin + 1]
    tope = float(max(ventana["casos_4"].max(), ventana["limite_4"].max()))

    eje_x = alt.X(
        "fecha:T",
        title=None,
        axis=alt.Axis(labelExpr=f"{MESES_JS}[month(datum.value)] + ' ' + year(datum.value)",
                      tickCount=8, grid=False),  # fmt: skip
    )
    eje_y = alt.Y("limite_4:Q", title="Casos en 4 semanas", scale=alt.Scale(domain=[0, tope * 1.2]))
    capas = [
        alt.Chart(ventana)
        .mark_area(color="#B8D6CA", opacity=0.6)
        .encode(x=eje_x, y=eje_y, y2="cero:Q"),
        alt.Chart(ventana).mark_line(color="#075E59", strokeDash=[5, 3], strokeWidth=1.5)
        .encode(x="fecha:T", y="limite_4:Q"),
        alt.Chart(antes).mark_line(color=TINTA, strokeWidth=2.4).encode(
            x="fecha:T",
            y="casos_4:Q",
            tooltip=[alt.Tooltip("fecha:T", title="Semana que termina", format="%d/%m/%Y"),
                     alt.Tooltip("casos_4:Q", title="Casos en 4 semanas"),
                     alt.Tooltip("limite_4:Q", title="Límite de lo normal", format=".0f")],
        ),  # fmt: skip
    ]
    corte = s.at[i, "fecha"]
    regla = pd.DataFrame({"fecha": [corte], "y": [tope * 1.14], "texto": [aviso]})
    capas += [
        alt.Chart(regla).mark_rule(color="#075E59", strokeWidth=1.5).encode(x="fecha:T"),
        alt.Chart(regla).mark_text(align="right", dx=-6, fontSize=13, fontWeight="bold",
                                   color=color_aviso).encode(x="fecha:T", y="y:Q", text="texto:N"),
    ]  # fmt: skip
    if revelar and fin > i:
        brote = hubo_brote(int(s.at[fin, "casos_4"]), float(s.at[fin, "limite_4"]))
        final = pd.DataFrame(
            {
                "fecha": [s.at[fin, "fecha"]],
                "casos_4": [s.at[fin, "casos_4"]],
                "texto": ["hubo brote" if brote else "no hubo brote"],
            }
        )
        capas += [
            alt.Chart(despues).mark_line(color=GRIS_DESPUES, strokeDash=[2, 3], strokeWidth=2.4)
            .encode(x="fecha:T", y="casos_4:Q",
                    tooltip=[alt.Tooltip("fecha:T", title="Semana que termina", format="%d/%m/%Y"),
                             alt.Tooltip("casos_4:Q", title="Casos en 4 semanas (después)")]),
            alt.Chart(final).mark_point(size=110, filled=brote, strokeWidth=2.5,
                                        color="#CD3939" if brote else "#075E59",
                                        shape="circle").encode(x="fecha:T", y="casos_4:Q"),
            alt.Chart(final).mark_text(align="left", dx=9, fontSize=12, fontWeight="bold",
                                       color="#A82B2B" if brote else "#075E59")
            .encode(x="fecha:T", y="casos_4:Q", text="texto:N"),
        ]  # fmt: skip
    return alt.layer(*capas).properties(height=320)
