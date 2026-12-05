"""Tabla municipio-semana de dengue, canal endémico y variables para anticipar brotes.

Cada fila es un municipio en una semana ``t``. Las variables usan solo datos hasta ``t``;
la etiqueta mira las ``HORIZONTE`` semanas siguientes.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from dengue_ruta.weeks import weeks_in_year

PRIMER_ANO, ULTIMO_ANO = 2007, 2024  # entrenamiento y pruebas ya publicadas
ANO_MAPA = 2025  # los mapas llegan hasta aquí (microdatos del Portal Sivigila)
HORIZONTE = 4  # semanas que se anticipan (y ancho de la ventana)
ANOS_CANAL = 5  # años anteriores que definen lo esperado
T_95 = 2.776  # t de Student, 4 grados de libertad
MIN_BROTE = 5  # casos en 4 semanas para hablar de brote
MIN_ANUAL = 20  # casos en las últimas 52 semanas para evaluar un municipio
VECINOS = 8

DECISIONES = [
    "Se suman dengue (210) y dengue grave (220).",
    "Histórico 4hyg-wa9d hasta 2022; wns8-p38i desde 2023. En 2022, que está en los dos, "
    "suman los mismos casos (comparación en data/raw/municipios/cruce_2022.json).",
    "Semana sin registro = 0 casos.",
    "Se descartan códigos sin municipio en DIVIPOLA (desconocido o exterior).",
    "2025 sale de los microdatos del Portal Sivigila: solo dengue (210), sin personas "
    "contagiadas en el exterior ni municipios que no aparecían hasta 2024.",
    f"Canal: media geométrica de la misma ventana en los {ANOS_CANAL} años anteriores; "
    "límite = límite superior del IC 95 %. No se excluyen años epidémicos.",
    f"Brote: casos de {HORIZONTE} semanas sobre el límite y al menos {MIN_BROTE}.",
    f"Solo se evalúan municipios con {MIN_ANUAL} o más casos en las últimas 52 semanas.",
    "Sin población ni clima en esta versión.",
]


@dataclass
class Series:
    municipios: pd.DataFrame  # cod, nombre, departamento, lat, lon
    semanas: pd.DataFrame  # ano, semana
    casos: np.ndarray  # municipio x semana


def calendar(hasta: int = ULTIMO_ANO) -> pd.DataFrame:
    return pd.DataFrame(
        [
            (year, week)
            for year in range(PRIMER_ANO, hasta + 1)
            for week in range(1, weeks_in_year(year) + 1)
        ],
        columns=["ano", "semana"],
    )


def build_series(
    counts: pd.DataFrame, divipola: pd.DataFrame, hasta: int = ULTIMO_ANO
) -> tuple[Series, dict]:
    """Rejilla completa municipio x semana a partir de los registros con casos."""
    data = counts.copy()
    data["cod"] = data["cod_mun_o"].astype(int).astype(str).str.zfill(5)
    known = data["cod"].isin(divipola["cod_mpio"])
    weeks = calendar(hasta)
    in_calendar = pd.MultiIndex.from_frame(data[["ano", "semana"]]).isin(
        pd.MultiIndex.from_frame(weeks)
    )
    quality = {
        "filas_entrada": len(data),
        "casos_entrada": int(data["conteo"].sum()),
        "casos_sin_municipio": int(data.loc[~known, "conteo"].sum()),
        "casos_semana_invalida": int(data.loc[known & ~in_calendar, "conteo"].sum()),
        "duplicados": int(data.duplicated(["ano", "semana", "cod_eve", "cod"]).sum()),
    }
    if quality["duplicados"]:
        raise ValueError("Hay registros duplicados por año, semana, evento y municipio.")
    data = data[known & in_calendar]
    table = data.pivot_table(
        index="cod", columns=["ano", "semana"], values="conteo", aggfunc="sum", fill_value=0
    )
    table = table.reindex(columns=pd.MultiIndex.from_frame(weeks), fill_value=0)

    info = divipola.set_index("cod_mpio").loc[table.index]
    municipios = pd.DataFrame(
        {
            "cod": table.index,
            "nombre": info["nom_mpio"].to_numpy(),
            "departamento": info["dpto"].to_numpy(),
            "lat": info["latitud"].str.replace(",", ".").astype(float).to_numpy(),
            "lon": info["longitud"].str.replace(",", ".").astype(float).to_numpy(),
        }
    )
    quality["municipios"] = len(municipios)
    quality["semanas"] = len(weeks)
    quality["casos_salida"] = int(table.to_numpy().sum())
    return Series(municipios, weeks, table.to_numpy(dtype=float)), quality


def window_sum(cases: np.ndarray, width: int) -> np.ndarray:
    """Suma de las ``width`` semanas que terminan en cada columna (NaN al comienzo)."""
    total = np.cumsum(np.pad(cases, ((0, 0), (1, 0))), axis=1)
    out = np.full(cases.shape, np.nan)
    out[:, width - 1 :] = total[:, width:] - total[:, :-width]
    return out


def endemic_limit(cases: np.ndarray, weeks: pd.DataFrame) -> np.ndarray:
    """Límite esperado de la ventana de ``HORIZONTE`` semanas que *empieza* en cada columna."""
    ahead = np.full(cases.shape, np.nan)
    ahead[:, : -(HORIZONTE - 1)] = window_sum(cases, HORIZONTE)[:, HORIZONTE - 1 :]
    index = {(a, s): i for i, (a, s) in enumerate(weeks.itertuples(index=False))}
    limit = np.full(cases.shape, np.nan)
    for (year, week), column in index.items():
        if year - ANOS_CANAL < PRIMER_ANO:
            continue
        previous = [
            index[(y, min(week, weeks_in_year(y)))] for y in range(year - ANOS_CANAL, year)
        ]
        logs = np.log1p(ahead[:, previous])
        upper = logs.mean(axis=1) + T_95 * logs.std(axis=1, ddof=1) / np.sqrt(ANOS_CANAL)
        limit[:, column] = np.expm1(upper)
    return limit


def neighbours(municipios: pd.DataFrame, k: int = VECINOS) -> np.ndarray:
    """Índices de los ``k`` municipios más cercanos (distancia aproximada en el plano)."""
    lat = np.radians(municipios["lat"].to_numpy())
    lon = np.radians(municipios["lon"].to_numpy()) * np.cos(lat.mean())
    distance = (lat[:, None] - lat[None, :]) ** 2 + (lon[:, None] - lon[None, :]) ** 2
    np.fill_diagonal(distance, np.inf)
    return np.argsort(distance, axis=1)[:, : min(k, len(municipios) - 1)]


def build_table(series: Series) -> pd.DataFrame:
    """Variables, etiqueta y referencias simples por municipio y semana."""
    cases, weeks = series.casos, series.semanas
    n_muni, n_weeks = cases.shape
    recent = window_sum(cases, 4)
    limit = endemic_limit(cases, weeks)

    def shift(values: np.ndarray, k: int) -> np.ndarray:
        """Valor de la columna ``t - k`` (``k`` negativo mira adelante)."""
        out = np.full(values.shape, np.nan)
        if k >= 0:
            out[:, k:] = values[:, : n_weeks - k]
        else:
            out[:, :k] = values[:, -k:]
        return out

    limit_now = shift(limit, HORIZONTE - 1)  # ventana t-3..t
    limit_next = shift(limit, -1)  # ventana t+1..t+4
    future = shift(recent, -HORIZONTE)
    outbreak_now = ((recent > limit_now) & (recent >= MIN_BROTE)).astype(float)
    outbreak_next = ((future > limit_next) & (future >= MIN_BROTE)).astype(float)
    previous = shift(recent, 4)

    near = neighbours(series.municipios)
    departments = pd.factorize(series.municipios["departamento"])[0]
    department_share = np.zeros(cases.shape)
    for code in np.unique(departments):
        rows = departments == code
        department_share[rows] = outbreak_now[rows].mean(axis=0)
    national = recent.sum(axis=0)
    national_trend = np.full(n_weeks, np.nan)
    national_trend[4:] = np.log1p(national[4:]) - np.log1p(national[:-4])

    log = np.log1p
    angle = 2 * np.pi * weeks["semana"].to_numpy() / 52.18
    annual = window_sum(cases, 52)
    features = {
        "casos_t0": log(cases),
        "casos_t1": log(shift(cases, 1)),
        "casos_t2": log(shift(cases, 2)),
        "casos_t3": log(shift(cases, 3)),
        "casos_4s": log(recent),
        "casos_4s_antes": log(previous),
        "casos_12s": log(window_sum(cases, 12)),
        "casos_52s": log(annual),
        "tendencia": log(recent) - log(previous),
        "limite_actual": log(limit_now),
        "limite_proximo": log(limit_next),
        "distancia_actual": log(recent) - log(limit_now),
        "distancia_proximo": log(recent) - log(limit_next),
        "vecinos_casos": log(recent[near].sum(axis=1)),
        "vecinos_tendencia": log(recent[near].sum(axis=1)) - log(previous[near].sum(axis=1)),
        "vecinos_en_brote": outbreak_now[near].mean(axis=1),
        "departamento_en_brote": department_share,
        "pais_en_brote": np.tile(outbreak_now.mean(axis=0), (n_muni, 1)),
        "pais_tendencia": np.tile(national_trend, (n_muni, 1)),
        "sin_semana": np.tile(np.sin(angle), (n_muni, 1)),
        "cos_semana": np.tile(np.cos(angle), (n_muni, 1)),
    }

    year = weeks["ano"].to_numpy()
    end_year = np.full(n_weeks, 0)
    end_year[:-HORIZONTE] = year[HORIZONTE:]
    usable = (
        (annual >= MIN_ANUAL)
        & ~np.isnan(limit_now)
        & ~np.isnan(limit_next)
        & ~np.isnan(future)
    )
    muni, week = np.nonzero(usable)
    table = pd.DataFrame(
        {
            "cod": series.municipios["cod"].to_numpy()[muni],
            "ano": year[week],
            "semana": weeks["semana"].to_numpy()[week],
            "t": week,
            "ano_fin": end_year[week],
            "casos_ultimas_4": recent[muni, week].astype(int),
            "casos_proximas_4": future[muni, week].astype(int),
            "limite": limit_next[muni, week].round(1),
            "en_brote_hoy": outbreak_now[muni, week].astype(int),
            "brote": outbreak_next[muni, week].astype(int),
        }
    )
    for name, values in features.items():
        table[name] = values[muni, week].astype("float32")
    table.attrs["variables"] = list(features)
    return table


def load(raw: Path, hasta: int = ULTIMO_ANO) -> tuple[Series, dict]:
    """Casos hasta el año ``hasta``.

    Los municipios son los que ya aparecían hasta ``ULTIMO_ANO``: así agregar un año no
    cambia las variables de vecindad con las que se entrenó y probó el modelo.
    """
    folder = raw / "municipios"
    counts = pd.concat(
        [pd.read_csv(path) for path in sorted(folder.glob("dengue_municipios_*.csv"))],
        ignore_index=True,
    )
    divipola = pd.read_csv(folder / "divipola.csv", dtype=str)
    counts = counts[counts["ano"] <= hasta]
    conocidos = counts.loc[counts["ano"] <= ULTIMO_ANO, "cod_mun_o"]
    conocido = counts["cod_mun_o"].isin(conocidos)
    series, calidad = build_series(counts[conocido], divipola, hasta)
    calidad["casos_municipios_nuevos"] = int(counts.loc[~conocido, "conteo"].sum())
    return series, calidad
