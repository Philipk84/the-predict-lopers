"""Vista IPS: preavisos por franja y prioridad, y pronóstico municipal por separado."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pandas as pd
import streamlit as st

from dengue_ruta import store
from dengue_ruta.config import Paths

paths = Paths()
st.title("Tablero de la IPS")
st.caption(f"{store.IPS_DEMO} · datos ficticios · sin autenticación (solo demo)")

st.header("Próximas horas: preavisos")
preavisos = store.listar_preavisos(paths.app_db)
if not preavisos:
    st.info("Aún no hay preavisos. Envíe uno desde la vista paciente.")
else:
    tabla = pd.DataFrame(preavisos)
    pendientes = tabla[tabla["estado"].isin(["enviado", "recibido"])]
    columnas = st.columns(len(store.FRANJAS))
    for columna, franja in zip(columnas, store.FRANJAS, strict=True):
        del_tramo = pendientes[pendientes["franja"] == franja]
        columna.metric(franja, len(del_tramo))
        columna.caption(f"{(del_tramo['prioridad'] == 'urgencias').sum()} de urgencias")
    st.dataframe(
        tabla[["codigo", "prioridad", "franja", "estado", "hora_aviso", "motivos"]],
        hide_index=True,
    )
    codigo = st.selectbox("Código", tabla["codigo"])
    estado = st.selectbox("Nuevo estado", store.ESTADOS, index=1)
    if st.button("Actualizar estado"):
        store.cambiar_estado(paths.app_db, codigo, estado)
        st.rerun()

st.header("Próxima semana: casos notificados en Cali")
st.caption("Indicador municipal (SIVIGILA, evento 210). No estima llegadas a esta IPS.")
archivo = paths.gold / "pronosticos.csv"
if not archivo.is_file():
    st.info("Falta el pronóstico. Ejecute: dengue-ruta run y dengue-ruta forecast")
    st.stop()

pronosticos = pd.read_csv(archivo)
metricas = json.loads((paths.gold / "metricas_pronostico.json").read_text(encoding="utf-8"))
semana = st.select_slider(
    f"Semana histórica de {int(pronosticos['ano'].iloc[0])}", options=list(pronosticos["semana"])
)
fila = pronosticos[pronosticos["semana"] == semana].iloc[0]
a, b, c = st.columns(3)
a.metric("Estimado", int(round(fila["estimado"])))
b.metric("Observado", int(fila["observado"]))
c.metric("Umbral de aviso", int(round(fila["umbral"])))
if fila["aviso"]:
    st.warning("La estimación supera el umbral: revise la preparación de la IPS.")
st.line_chart(pronosticos.set_index("semana")[["observado", "estimado", "umbral"]])

st.subheader("Qué tan bien funciona (evaluación retrospectiva)")
st.write(f"Modelo mostrado: `{metricas['modelo_seleccionado']}`, elegido con 2023.")
st.dataframe(pd.DataFrame(metricas["prueba_2024"]).T)
