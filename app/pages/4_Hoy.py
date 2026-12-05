"""Aviso de brote por departamento: misma fuente, regla y semana que el mapa por municipio."""

import json
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from dengue_ruta import sesion
from dengue_ruta import vista_mapa as vista
from dengue_ruta.config import Paths
from dengue_ruta.models.actual import DEPARTAMENTOS, DISTRITOS
from dengue_ruta.weeks import week_start_date

sesion.exigir()
st.title("Aviso de brote por departamento")

paths = Paths()
archivos = {
    "dep": paths.gold / "departamento" / "probabilidades_departamento.csv",
    "metricas": paths.gold / "departamento" / "metricas_departamento.json",
    "mun": paths.gold / "brote" / "probabilidades_brote.csv",
}
if not all(ruta.is_file() for ruta in archivos.values()):
    st.info(
        "Faltan resultados. Ejecute: python -m dengue_ruta.models.brote y luego "
        "python -m dengue_ruta.models.departamento"
    )
    st.stop()


@st.cache_data
def cargar(ruta: str, version: float) -> pd.DataFrame:
    return pd.read_csv(ruta, dtype={"cod": str})


datos = cargar(str(archivos["dep"]), archivos["dep"].stat().st_mtime)
municipal = cargar(str(archivos["mun"]), archivos["mun"].stat().st_mtime)
metricas = json.loads(archivos["metricas"].read_text(encoding="utf-8"))

st.info(vista.AVISO_DATOS)
st.caption(
    "Cada departamento suma los casos de todos sus municipios, incluidos los distritos "
    "(Barranquilla, Cartagena, Santa Marta, Cali y Buenaventura). Un departamento en rojo no "
    "significa que todos sus municipios lo estén."
)

a, b = st.columns([3, 2])
semanas = sorted({(int(a), int(s)) for a, s in zip(datos["ano"], datos["semana"], strict=True)})
ano, semana = vista.elegir_semana(semanas, a)
revelar = vista.interruptor_revelar(b)
corte = week_start_date(int(ano), int(semana)) + timedelta(days=6)
st.caption(
    f"Con datos hasta el **{vista.fecha(corte)}**, avisa del "
    f"**{vista.fecha(corte + timedelta(days=1))}** al "
    f"**{vista.fecha(corte + timedelta(days=28))}**."
)

hoy = datos[(datos["ano"] == ano) & (datos["semana"] == semana)].set_index("territorio")
mun = municipal[(municipal["ano"] == ano) & (municipal["semana"] == semana)]

x, y, z = st.columns(3)
x.metric("Departamentos evaluados", len(hoy))
y.metric("Con probabilidad de 50 % o más", int((hoy["probabilidad"] >= vista.AVISO).sum()))
if revelar:
    dep_ok, mun_ok = vista.aciertos(hoy["probabilidad"], hoy["brote"]), vista.aciertos(
        mun["probabilidad"], mun["brote"]
    )
    z.metric(
        "Departamentos acertados",
        f"{dep_ok['acertados']} de {dep_ok['total']}",
        help="Avisados que tuvieron brote más no avisados que no lo tuvieron.",
    )
    st.markdown(
        f"**Esa semana, en los dos niveles** (aviso = 50 % o más):\n"
        f"- Departamentos: se cumplieron **{dep_ok['avisos_cumplidos']} de {dep_ok['avisos']}** "
        f"avisos y se avisaron **{dep_ok['brotes_avisados']} de {dep_ok['brotes']}** brotes.\n"
        f"- Municipios: se cumplieron **{mun_ok['avisos_cumplidos']} de {mun_ok['avisos']}** "
        f"avisos y se avisaron **{mun_ok['brotes_avisados']} de {mun_ok['brotes']}** brotes."
    )
else:
    z.metric("Ya en brote esa semana", int(hoy["en_brote_hoy"].sum()))

distritos_de: dict[str, list[str]] = {}
for cod in DISTRITOS:
    distritos_de.setdefault(DEPARTAMENTOS[cod[:2]], []).append(cod)
mun_por_cod = mun.set_index("cod")

geo = vista.geometria_ligera(vista.GEOMETRIA.stat().st_mtime)
piezas = []
for territorio in geo["territorios"]:
    nombre = territorio["nombre"]
    if nombre in hoy.index:
        fila = hoy.loc[nombre]
        p = float(fila["probabilidad"])
        if revelar:
            texto_res, color = vista.RESULTADOS[(p >= vista.AVISO, bool(fila["brote"]))]
        else:
            color = vista.color_de(p)
        texto = (
            f"{nombre}: {p:.0%}\n"
            f"Casos últimas 4 semanas: {int(fila['casos_ultimas_4'])} "
            f"(límite {fila['limite_ahora']:.0f})"
        )
        if revelar:
            texto += f"\nDespués: {int(fila['casos_proximas_4'])} casos · {texto_res}"
        for cod in distritos_de.get(nombre, []):
            if cod in mun_por_cod.index:
                d = mun_por_cod.loc[cod]
                texto += f"\nIncluye {DISTRITOS[cod]}: {d['probabilidad']:.0%}"
    else:
        color, texto = vista.SIN_DATO, f"{nombre}: sin evaluar (menos de 20 casos en el año)"
    piezas.append({"d": territorio["d"], "c": color, "t": texto})
piezas.sort(key=lambda p: -len(p["d"]))  # los territorios pequeños, encima

if revelar:
    claves = [(color, texto) for texto, color in vista.RESULTADOS.values()]
else:
    claves = [(color, texto) for _, texto, color in vista.NIVELES]
components.html(
    vista.mapa_html(
        piezas,
        claves + [(vista.SIN_DATO, "Sin evaluar")],
        titulo="Aviso (50 % o más) frente a lo que pasó" if revelar else "Probabilidad de brote",
        explicacion=(
            "Pasa el cursor sobre un departamento para ver su probabilidad y sus casos. "
            + (
                "Los colores comparan el aviso con lo que ocurrió en las 4 semanas siguientes."
                if revelar
                else "Es la misma semana que el historial por municipio."
            )
        ),
        badge=f"Departamental · aviso del {vista.fecha(corte)} para las 4 semanas siguientes",
        tipo="dep",
        geo=geo,
        alto=640,
    ),
    height=830,
    scrolling=False,
)
st.caption(
    "Contornos: geoBoundaries (DANE, 2020), CC BY 4.0. San Andrés y Providencia van en el recuadro "
    "de abajo a la izquierda, ampliadas y fuera de escala."
)

st.subheader("Casos semanales y avisos")
serie_ruta = paths.gold / "departamento" / "serie_departamento.csv"
if serie_ruta.is_file():
    serie = cargar(str(serie_ruta), serie_ruta.stat().st_mtime)
    opciones = ["Todo el país", *sorted(hoy.index)]
    elegido = st.selectbox(
        "Departamento del gráfico",
        opciones,
        index=opciones.index("Valle del Cauca") if "Valle del Cauca" in opciones else 0,
        key="grafico_territorio",
    )
    if elegido == "Todo el país":
        avisados = int((hoy["probabilidad"] >= vista.AVISO).sum())
        aviso_texto = f"{avisados} de {len(hoy)} departamentos con aviso"
        color_aviso = vista.color_texto(None)
    else:
        p = float(hoy.at[elegido, "probabilidad"])
        aviso_texto = f"aviso: {p:.0%}"
        color_aviso = vista.color_texto(p)
    st.altair_chart(
        vista.grafico_casos(
            serie[serie["territorio"] == elegido], ano, semana, aviso_texto, color_aviso, revelar
        ),
        use_container_width=True,
    )
    st.caption(vista.LEYENDA_CASOS)
    if not revelar:
        st.caption(vista.SIN_REVELAR)

st.subheader("Departamentos, de mayor a menor probabilidad")
tabla = (
    hoy.reset_index()
    .sort_values("probabilidad", ascending=False)
    .assign(
        Probabilidad=lambda t: t["probabilidad"] * 100,
        **{"En brote esa semana": lambda t: t["en_brote_hoy"].map({1: "Sí", 0: "No"})},
    )
    .rename(
        columns={
            "territorio": "Departamento",
            "casos_ultimas_4": "Casos últimas 4 semanas",
            "limite_ahora": "Límite esperado",
        }
    )
)
columnas = ["Departamento", "Probabilidad", "Casos últimas 4 semanas", "Límite esperado",
            "En brote esa semana"]  # fmt: skip
if revelar:
    tabla["Casos 4 semanas después"] = tabla["casos_proximas_4"]
    tabla["Hubo brote"] = tabla["brote"].map({1: "Sí", 0: "No"})
    columnas += ["Casos 4 semanas después", "Hubo brote"]
st.dataframe(
    tabla[columnas],
    hide_index=True,
    column_config={
        "Probabilidad": st.column_config.NumberColumn(format="%.0f %%"),
        "Límite esperado": st.column_config.NumberColumn(format="%.0f"),
    },
)

with st.expander("Cómo se calcula y qué tan bien funciona en los dos niveles"):
    nivel = {fila["modelo"]: fila for fila in metricas["por_nivel"]}
    d, m = nivel["departamento"], nivel["municipio"]
    st.markdown(
        "- **Brote:** casos de 4 semanas por encima del límite esperado según los 5 años "
        "anteriores y al menos 5 casos. Es la misma regla para departamentos y municipios.\n"
        f"- **Modelo:** el mismo tipo ({metricas['elegido']}) y las mismas variables en los dos "
        "niveles, entrenado con 2012-2022 y probado con 2023-2024, años que no vio.\n"
        "- **Prueba 2023-2024, departamentos:** se cumplió el "
        f"**{d['aciertos_de_los_avisos']:.0%}** "
        f"de los avisos y se avisó el **{d['brotes_detectados']:.0%}** de los brotes.\n"
        f"- **Prueba 2023-2024, municipios:** **{m['aciertos_de_los_avisos']:.0%}** y "
        f"**{m['brotes_detectados']:.0%}**.\n"
        "- En esos años hubo mucho dengue; en un año tranquilo habrá menos aciertos. "
        "No usa clima ni población (se probaron en municipios y no mejoraron)."
    )
    st.dataframe(pd.DataFrame(metricas["por_nivel"]).set_index("modelo"))

st.subheader("Contraste con el boletín del INS (semana 46 de 2026)")
contraste = paths.gold / "actual" / "probabilidades_actual.csv"
if not contraste.is_file():
    st.info("Falta el contraste. Ejecute: python -m dengue_ruta.models.actual")
    st.stop()
boletin = pd.read_csv(contraste)
meta_boletin = json.loads(
    (paths.gold / "actual" / "metricas_actual.json").read_text(encoding="utf-8")
)
ins_encima = boletin["situacion_ins"] == "Por encima"
nuestra = boletin["en_brote_hoy"] == 1
boletin["coincide"] = ins_encima == nuestra
distintos = boletin[~boletin["coincide"]]

st.markdown(
    "Una misma pregunta, contestada por dos lados: **¿el territorio ya estaba por encima de "
    "lo normal en la semana 46 de 2026?** A la izquierda, nuestra regla de brote aplicada a los "
    "casos del boletín; arriba, la clasificación del INS."
)
cruce = pd.DataFrame(
    {
        "INS: por encima": [int((nuestra & ins_encima).sum()), int((~nuestra & ins_encima).sum())],
        "INS: alerta o dentro": [
            int((nuestra & ~ins_encima).sum()),
            int((~nuestra & ~ins_encima).sum()),
        ],
    },
    index=["Nuestra regla: por encima", "Nuestra regla: no"],
)
st.table(cruce)
st.markdown(
    f"**Coinciden {meta_boletin['coincide_con_ins']} de {len(boletin)} territorios.** Los "
    f"{len(distintos)} que no coinciden van todos en la misma dirección: el INS los pone por "
    "encima y nuestra regla no. La diferencia está en cómo se calcula «lo normal»: el INS usa su "
    "propio canal endémico y nosotros, los años 2020 a 2024 sin el más alto (datos.gov.co no "
    "tiene 2025). No es un error "
    "del pronóstico: son dos definiciones distintas."
)
st.dataframe(
    distintos.assign(
        **{
            "Según el INS": distintos["situacion_ins"],
            "Casos semanas 43-46": distintos["casos_recientes"],
        }
    ).rename(columns={"entidad": "Territorio que no coincide"})[
        ["Territorio que no coincide", "Según el INS", "Casos semanas 43-46"]
    ],
    hide_index=True,
)
with st.expander("Pronóstico del modelo del boletín para las semanas 47 a 50 (aparte)"):
    validacion = json.loads(
        (paths.gold / "actual" / "metricas_validacion_2026.json").read_text(encoding="utf-8")
    )
    en_2026 = {f["alternativa"]: f for f in validacion["total"] if f["casos"] == "todos"}
    m26, s26 = en_2026[validacion["modelo"]], en_2026["cerca_del_limite"]
    st.markdown(
        "Esto es otra cosa: no dice cómo está el territorio, sino qué tan probable es un brote "
        "en las 4 semanas siguientes. Este de las semanas 47 a 50 todavía no se puede "
        f"comprobar.\n\nEl mismo método sí se probó con los boletines 39 y 43 de 2026: se "
        f"cumplieron {m26['cumplidos']} de {m26['avisos']} avisos y se detectaron "
        f"{m26['cumplidos']} de {m26['brotes']} brotes; la regla simple logró {s26['cumplidos']} "
        f"de {s26['avisos']} y {s26['cumplidos']} de {s26['brotes']}. **En 2026 el modelo no la "
        "superó.** Las cifras del INS aún cambian."
    )
    st.dataframe(
        boletin.assign(Probabilidad=boletin["probabilidad"] * 100)
        .rename(columns={"entidad": "Territorio", "situacion_ins": "Según el INS hoy"})[
            ["Territorio", "Probabilidad", "Según el INS hoy"]
        ],
        hide_index=True,
        column_config={"Probabilidad": st.column_config.NumberColumn(format="%.0f %%")},
    )
st.caption(
    "Este contraste usa otra fecha y otra fuente que el resto de la página: los casos de "
    "noviembre de 2026 del Boletín Epidemiológico del INS, que solo trae departamentos y cinco "
    "distritos. Los mapas y el gráfico usan los casos por municipio de 2023 y 2024. Por eso "
    "sirve para comparar con la clasificación oficial, no para medir aciertos."
)
