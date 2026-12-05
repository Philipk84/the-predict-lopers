"""Probabilidad de brote por departamento con la misma fuente, regla y modelo que por municipio.

- Los casos de cada departamento son la suma de los de sus municipios (SIVIGILA en
  datos.gov.co, 2007-2024). Los distritos (Barranquilla, Cartagena, Santa Marta, Cali y
  Buenaventura) cuentan dentro de su departamento; Bogotá D.C. queda aparte.
- La regla de brote, el canal endémico y las variables son las de ``datos.municipios``.
- El tipo de modelo es el que eligió el protocolo municipal (``metricas_brote.json``); se
  entrena 2012-2022 con las filas departamentales y se prueba con 2023-2024, igual que allá.

Uso (después de ``python -m dengue_ruta.models.brote``):
    python -m dengue_ruta.models.departamento
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as datos
from dengue_ruta.models.actual import DEPARTAMENTOS
from dengue_ruta.models.brote import MODELOS, SIMPLES, calibration, split
from dengue_ruta.models.common import markdown

BOGOTA = ("11", "Bogotá D.C.")
PAIS = ("00", "Todo el país")
SERIE_DESDE = 2022  # primer año de la serie semanal que muestran las páginas
AVISO = 0.5  # desde esta probabilidad se cuenta como aviso, en los dos niveles
NOMBRES = {**DEPARTAMENTOS, BOGOTA[0]: BOGOTA[1]}


def series_departamentos(series: datos.Series) -> datos.Series:
    """Suma los casos de los municipios de cada departamento (los dos primeros dígitos)."""
    codigos = series.municipios["cod"].str[:2].to_numpy()
    desconocidos = sorted(set(codigos) - set(NOMBRES))
    if desconocidos:
        raise ValueError(f"Códigos de departamento sin nombre: {desconocidos}")
    orden = sorted(set(codigos))
    casos = np.stack([series.casos[codigos == c].sum(axis=0) for c in orden])
    lugares = series.municipios.assign(dep=codigos).groupby("dep")[["lat", "lon"]].mean()
    municipios = pd.DataFrame(
        {
            "cod": orden,
            "nombre": [NOMBRES[c] for c in orden],
            "departamento": [NOMBRES[c] for c in orden],
            "lat": lugares.loc[orden, "lat"].to_numpy(),
            "lon": lugares.loc[orden, "lon"].to_numpy(),
        }
    )
    return datos.Series(municipios, series.semanas, casos)


HORIZONTE_SEMANAS = datos.HORIZONTE


def hubo_brote(casos_4: float, limite_4: float) -> bool:
    """La regla de brote de ``datos.municipios`` aplicada a una ventana de 4 semanas."""
    return bool(casos_4 > limite_4 and casos_4 >= datos.MIN_BROTE)


def serie_filas(
    casos: np.ndarray, codigos: list[str], nombres: list[str], semanas: pd.DataFrame
) -> pd.DataFrame:
    """Casos de 4 semanas y su límite, semana a semana, para cada fila de ``casos``.

    Es la misma ventana y el mismo canal endémico de la regla de brote: hay brote cuando
    ``casos_4`` supera ``limite_4`` (con al menos ``MIN_BROTE`` casos). Sirve igual para
    departamentos y municipios.
    """
    recientes = datos.window_sum(casos, datos.HORIZONTE)
    limite = np.full(casos.shape, np.nan)
    limite[:, datos.HORIZONTE - 1 :] = datos.endemic_limit(casos, semanas)[
        :, : -(datos.HORIZONTE - 1)
    ]  # límite de la ventana que termina en cada semana
    semanas = semanas.reset_index(drop=True)
    visibles = np.flatnonzero(semanas["ano"].to_numpy() >= SERIE_DESDE)
    filas = []
    for i, (cod, nombre) in enumerate(zip(codigos, nombres, strict=True)):
        filas.append(
            pd.DataFrame(
                {
                    "cod": cod,
                    "territorio": nombre,
                    "ano": semanas["ano"].to_numpy()[visibles],
                    "semana": semanas["semana"].to_numpy()[visibles],
                    "casos_semana": casos[i, visibles].astype(int),
                    "casos_4": recientes[i, visibles].astype(int),
                    "limite_4": limite[i, visibles].round(1),
                }
            )
        )
    return pd.concat(filas, ignore_index=True)


def serie(deps: datos.Series) -> pd.DataFrame:
    """Serie de cada departamento y del país entero (código ``00``)."""
    casos = np.vstack([deps.casos, deps.casos.sum(axis=0)])
    codigos = [*deps.municipios["cod"], PAIS[0]]
    nombres = [*deps.municipios["nombre"], PAIS[1]]
    return serie_filas(casos, codigos, nombres, deps.semanas)


def evaluar(y: np.ndarray, p: np.ndarray, en_brote: np.ndarray, umbral: float = AVISO) -> dict:
    """Las mismas cifras para los dos niveles: avisos desde ``umbral``."""
    aviso = p >= umbral
    nuevos = en_brote == 0
    return {
        "precision_promedio": average_precision_score(y, p),
        "auc": roc_auc_score(y, p),
        "aciertos_de_los_avisos": y[aviso].mean() if aviso.any() else float("nan"),
        "brotes_detectados": y[aviso].sum() / y.sum(),
        "nuevos_precision_promedio": average_precision_score(y[nuevos], p[nuevos]),
    }


def redondear(filas: dict) -> list[dict]:
    return [
        {"modelo": nombre, **{k: round(float(v), 3) for k, v in valores.items()}}
        for nombre, valores in filas.items()
    ]


def run(paths: Paths) -> dict:
    metricas_mun = paths.gold / "brote" / "metricas_brote.json"
    if not metricas_mun.is_file():
        raise FileNotFoundError("Primero ejecute: python -m dengue_ruta.models.brote")
    elegido = json.loads(metricas_mun.read_text(encoding="utf-8"))["elegido"]
    if elegido not in MODELOS:
        raise ValueError("El protocolo municipal eligió una regla simple: no hay modelo.")

    series, _ = datos.load(paths.raw, datos.ANO_MAPA)
    deps = series_departamentos(series)
    tabla = datos.build_table(deps)
    variables = tabla.attrs["variables"]
    tabla["limite_ahora"] = np.expm1(tabla["limite_actual"].astype(float)).round(1)

    train = split(tabla, 2012, 2022)
    mapa = split(tabla, 2023, datos.ANO_MAPA)  # semanas que muestran las páginas
    modelo = MODELOS[elegido]().fit(train[variables], train["brote"])
    mapa = mapa.assign(probabilidad=modelo.predict_proba(mapa[variables])[:, 1])

    def comparar(filas: pd.DataFrame) -> dict:
        real, brote_hoy = filas["brote"].to_numpy(), filas["en_brote_hoy"].to_numpy()
        simples = {nombre: evaluar(real, filas[col].to_numpy(), brote_hoy, umbral=0.0 + 1e-9)
                   for nombre, col in SIMPLES.items()}  # fmt: skip
        return {**simples, elegido: evaluar(real, filas["probabilidad"].to_numpy(), brote_hoy)}

    test = mapa[mapa["ano_fin"] <= 2024]
    p, y = test["probabilidad"].to_numpy(), test["brote"].to_numpy()
    resultados = comparar(test)
    extra = comparar(mapa[mapa["ano"] == datos.ANO_MAPA])

    # mismas cifras para los municipios, con sus probabilidades de la prueba
    mun = pd.read_csv(paths.gold / "brote" / "probabilidades_brote.csv", dtype={"cod": str})
    mun = mun[mun["ano_fin"] <= 2024]
    municipal = evaluar(mun["brote"].to_numpy(), mun["probabilidad"].to_numpy(),
                        mun["en_brote_hoy"].to_numpy())  # fmt: skip

    resumen = {
        "fuente": "SIVIGILA: datos.gov.co (2007-2024) y microdatos del Portal Sivigila (2025)",
        "elegido": elegido,
        "aviso_desde": AVISO,
        "territorios": int(test["cod"].nunique()),
        "filas": {"entrenamiento": len(train), "prueba": len(test)},
        "frecuencia_brote_prueba": round(float(y.mean()), 3),
        "prueba_2023_2024": redondear(resultados),
        "prueba_2025": redondear(extra),
        "por_nivel": redondear({"departamento": resultados[elegido], "municipio": municipal}),
        "calibracion": calibration(y, p),
        "brier": round(float(brier_score_loss(y, p)), 4),
    }

    out = paths.gold / "departamento"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metricas_departamento.json").write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    columnas = ["cod", "ano", "semana", "casos_ultimas_4", "limite_ahora", "en_brote_hoy",
                "casos_proximas_4", "limite", "brote", "ano_fin"]  # fmt: skip
    salida = mapa[columnas].copy()
    salida.insert(1, "territorio", salida["cod"].map(NOMBRES))
    salida["probabilidad"] = np.round(mapa["probabilidad"].to_numpy(), 3)
    salida.to_csv(out / "probabilidades_departamento.csv", index=False)
    serie(deps).to_csv(out / "serie_departamento.csv", index=False)

    informe = [
        "# Brote de dengue por departamento (misma fuente y regla que por municipio)",
        "",
        "Generado por `python -m dengue_ruta.models.departamento`.",
        "",
        f"- Fuente: {resumen['fuente']}. Departamento = suma de sus municipios; los distritos "
        "cuentan dentro de su departamento y Bogotá D.C. va aparte.",
        f"- Modelo: **{elegido}**, el elegido por el protocolo municipal. Entrenado 2012-2022, "
        "probado 2023-2024.",
        f"- {resumen['territorios']} territorios; brote en "
        f"{resumen['frecuencia_brote_prueba']:.0%} de la prueba.",
        "",
        "## Regla de brote (la misma en los dos niveles)",
        "",
        *(f"- {linea}" for linea in datos.DECISIONES),
        "",
        "## Prueba 2023-2024 por departamento",
        "",
        "Las reglas simples avisan si su puntaje es positivo; el modelo, desde 50 %.",
        "",
        *markdown(resumen["prueba_2023_2024"]),
        "",
        "## Prueba extra: 2025 (mismo modelo, año que no se usó para nada)",
        "",
        *markdown(resumen["prueba_2025"]),
        "",
        "## Departamento frente a municipio (avisos desde 50 %)",
        "",
        *markdown(resumen["por_nivel"]),
        "",
        "## ¿La probabilidad es creíble?",
        "",
        *markdown(resumen["calibracion"]),
        "",
        f"Brier: {resumen['brier']}.",
    ]
    (out / "informe_departamento.md").write_text("\n".join(informe) + "\n", encoding="utf-8")
    return resumen


if __name__ == "__main__":
    print(json.dumps(run(Paths()), indent=1, ensure_ascii=False))
