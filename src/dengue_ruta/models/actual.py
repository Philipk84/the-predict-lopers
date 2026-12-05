"""Probabilidad actual de brote por departamento y distrito, a partir del boletín del INS.

El boletín solo entrega, por territorio, los casos de los dos últimos periodos de 4 semanas.
El modelo se entrena y se prueba con la historia 2007-2024 usando únicamente eso.

Lo esperado se calcula con 5 años que terminan dos años antes (en 2026: 2020-2024), porque
no hay datos de 2025, y se descarta el más alto de los cinco para que un año epidémico no
infle el límite. La prueba usa la misma regla. El descarte se decidió al comparar la
situación de la semana 46 de 2026 con la clasificación del INS (32 de 37 coinciden, frente
a 25 sin descartar), no con los resultados de la prueba.

Protocolo (fijado antes de mirar la prueba): entrenar 2013-2021, elegir con 2022 (precisión
promedio, el más simple a menos de 0,01 del mejor) y probar con 2023-2024.

Uso: python -m dengue_ruta.models.actual
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as datos
from dengue_ruta.models.brote import MODELOS, ORDEN, SIMPLES, TOLERANCIA, calibration
from dengue_ruta.models.common import markdown, simplest_within
from dengue_ruta.weeks import week_start_date, weeks_in_year

HUECO = 1  # años recientes sin datos que se saltan al calcular lo esperado
T_95_4 = 3.182  # t de Student, 3 grados de libertad (4 años tras descartar el más alto)
#: territorios "por encima del límite superior esperado" (boletín 47, tabla 14, semana 46)
INS_ENCIMA = [
    "Amazonas", "Antioquia", "Arauca", "Atlántico", "Bolívar", "Boyacá", "Caldas", "Casanare",
    "Cesar", "Chocó", "Cundinamarca", "Guaviare", "Magdalena", "Meta", "Norte de Santander",
    "Putumayo", "Quindío", "Risaralda", "Santander", "Sucre", "Tolima", "Valle del Cauca",
    "Vaupés",
]  # fmt: skip
INS_ALERTA = [
    "Archipiélago de San Andrés", "Barranquilla", "Buenaventura", "Cartagena", "Cauca",
    "Córdoba", "Huila", "Nariño",
]  # fmt: skip
DISTRITOS = {
    "08001": "Barranquilla",
    "13001": "Cartagena",
    "47001": "Santa Marta",
    "76001": "Cali",
    "76109": "Buenaventura",
}
DEPARTAMENTOS = {
    "05": "Antioquia", "08": "Atlántico", "13": "Bolívar", "15": "Boyacá", "17": "Caldas",
    "18": "Caquetá", "19": "Cauca", "20": "Cesar", "23": "Córdoba", "25": "Cundinamarca",
    "27": "Chocó", "41": "Huila", "44": "La Guajira", "47": "Magdalena", "50": "Meta",
    "52": "Nariño", "54": "Norte de Santander", "63": "Quindío", "66": "Risaralda",
    "68": "Santander", "70": "Sucre", "73": "Tolima", "76": "Valle del Cauca", "81": "Arauca",
    "85": "Casanare", "86": "Putumayo", "88": "Archipiélago de San Andrés", "91": "Amazonas",
    "94": "Guainía", "95": "Guaviare", "97": "Vaupés", "99": "Vichada",
}  # fmt: skip  (Bogotá no tiene población en riesgo)
VARIABLES = [
    "casos_4s", "casos_4s_antes", "tendencia", "limite_actual", "limite_proximo",
    "distancia_actual", "distancia_proximo", "en_brote_hoy", "pais_en_brote",
    "pais_tendencia", "sin_semana", "cos_semana",
]  # fmt: skip


def territory(code: str) -> str | None:
    """Nombre en el boletín del territorio al que pertenece un municipio."""
    return DISTRITOS.get(code) or DEPARTAMENTOS.get(code[:2])


def departamento(code: str) -> str | None:
    """Departamento real de un municipio: los distritos hacen parte del suyo."""
    return DEPARTAMENTOS.get(code[:2])


def aggregate(series: datos.Series, group=territory) -> tuple[list[str], np.ndarray]:
    names = series.municipios["cod"].map(group)
    table = pd.DataFrame(series.casos).groupby(names.to_numpy()).sum()
    return list(table.index), table.to_numpy()


def expected(cases: np.ndarray, index: dict, year: int, week: int) -> np.ndarray | None:
    """Límite esperado de la ventana de 4 semanas que empieza en (``year``, ``week``)."""
    starts = []
    for y in range(year - HUECO - datos.ANOS_CANAL, year - HUECO):
        column = index.get((y, min(week, weeks_in_year(y))))
        if column is None:
            return None
        starts.append(column)
    logs = np.log1p(np.stack([cases[:, c : c + 4].sum(axis=1) for c in starts], axis=1))
    logs = np.sort(logs, axis=1)[:, :-1]  # fuera el año más alto
    spread = logs.std(axis=1, ddof=1) / np.sqrt(logs.shape[1])
    return np.expm1(logs.mean(axis=1) + T_95_4 * spread)


def features(
    recent: np.ndarray,
    previous: np.ndarray,
    limit_now: np.ndarray,
    limit_next: np.ndarray,
    week: int,
) -> dict:
    log = np.log1p
    outbreak = (recent > limit_now) & (recent >= datos.MIN_BROTE)
    size = len(recent)
    angle = 2 * np.pi * week / 52.18
    return {
        "casos_4s": log(recent),
        "casos_4s_antes": log(previous),
        "tendencia": log(recent) - log(previous),
        "limite_actual": log(limit_now),
        "limite_proximo": log(limit_next),
        "distancia_actual": log(recent) - log(limit_now),
        "distancia_proximo": log(recent) - log(limit_next),
        "en_brote_hoy": outbreak.astype(float),
        "pais_en_brote": np.full(size, outbreak.mean()),
        "pais_tendencia": np.full(size, log(recent.sum()) - log(previous.sum())),
        "sin_semana": np.full(size, np.sin(angle)),
        "cos_semana": np.full(size, np.cos(angle)),
    }


def history(names: list[str], cases: np.ndarray, report: float = 1.0) -> pd.DataFrame:
    """Filas territorio x semana. ``report`` < 1 simula casos recientes aún sin reportar."""
    weeks = datos.calendar()
    keys = list(weeks.itertuples(index=False, name=None))
    index = {key: i for i, key in enumerate(keys)}
    rows = []
    for t in range(7, len(keys) - 4):
        current, following = keys[t - 3], keys[t + 1]
        limit_now = expected(cases, index, *current)
        limit_next = expected(cases, index, *following)
        if limit_now is None or limit_next is None:
            continue
        recent = cases[:, t - 3 : t + 1].sum(axis=1)
        previous = cases[:, t - 7 : t - 3].sum(axis=1)
        future = cases[:, t + 1 : t + 5].sum(axis=1)
        block = pd.DataFrame(
            features(recent * report, previous, limit_now, limit_next, keys[t][1])
        )
        block.insert(0, "entidad", names)
        block["t"] = t
        block["ano"] = keys[t][0]
        block["semana"] = keys[t][1]
        block["casos_recientes"] = recent.astype(int)
        block["limite"] = limit_next.round(0).astype(int)
        block["casos_proximas_4"] = future.astype(int)
        block["ano_fin"] = keys[t + 4][0]
        block["brote"] = ((future > limit_next) & (future >= datos.MIN_BROTE)).astype(int)
        rows.append(block)
    return pd.concat(rows, ignore_index=True)


def split(table: pd.DataFrame, first: int, last: int) -> pd.DataFrame:
    return table[(table["ano"] >= first) & (table["ano_fin"] <= last)]


def scores(train: pd.DataFrame, test: pd.DataFrame) -> dict:
    result = {name: test[column].to_numpy() for name, column in SIMPLES.items()}
    for name, make in MODELOS.items():
        model = make().fit(train[VARIABLES], train["brote"])
        result[name] = model.predict_proba(test[VARIABLES])[:, 1]
    return result


def evaluate(test: pd.DataFrame, name: str, score: np.ndarray) -> dict:
    y = test["brote"].to_numpy()
    new = test["en_brote_hoy"].to_numpy() == 0
    # una regla simple avisa si ya supera el límite; un modelo, desde 50 %
    flag = score > 0 if name in SIMPLES else score >= 0.5
    return {
        "precision_promedio": average_precision_score(y, score),
        "auc": roc_auc_score(y, score),
        "aciertos_de_los_avisos": y[flag].mean(),
        "brotes_detectados": y[flag].sum() / y.sum(),
        "nuevos_precision_promedio": average_precision_score(y[new], score[new]),
    }


def rounded(rows: dict) -> list[dict]:
    return [
        {"modelo": name, **{k: round(float(v), 3) for k, v in values.items()}}
        for name, values in rows.items()
    ]


def current_rows(names: list[str], cases: np.ndarray, bulletin: pd.DataFrame,
                 year: int, cut_week: int) -> pd.DataFrame:  # fmt: skip
    """Variables de hoy: casos del boletín y lo esperado según la historia."""
    index = {key: i for i, key in enumerate(datos.calendar().itertuples(index=False, name=None))}
    table = bulletin.set_index("entidad")
    missing = sorted(set(names) - set(table.index))
    if missing:
        raise ValueError(f"El boletín no trae estos territorios: {missing}")
    table = table.loc[names]
    recent = table["casos_se43_46"].to_numpy(dtype=float)
    previous = table["casos_se39_42"].to_numpy(dtype=float)
    limit_now = expected(cases, index, year, cut_week - 3)
    limit_next = expected(cases, index, year, cut_week + 1)
    out = pd.DataFrame(features(recent, previous, limit_now, limit_next, cut_week))
    out.insert(0, "entidad", names)
    out["casos_anteriores"] = previous.astype(int)
    out["casos_recientes"] = recent.astype(int)
    out["limite"] = limit_next.round(0).astype(int)
    return out


def run(paths: Paths, year: int = 2026, cut_week: int = 46) -> dict:
    series, _ = datos.load(paths.raw)
    names, cases = aggregate(series)
    table = history(names, cases)

    train, validation = split(table, 2013, 2021), split(table, 2022, 2022)
    development = {
        name: evaluate(validation, name, s) for name, s in scores(train, validation).items()
    }
    chosen = simplest_within(
        {name: v["precision_promedio"] for name, v in development.items()},
        ORDEN,
        tolerance=TOLERANCIA,
        higher_is_better=True,
    )

    train, test = split(table, 2013, 2022), split(table, 2023, 2024)
    tested = scores(train, test)
    results = {name: evaluate(test, name, s) for name, s in tested.items()}
    # mismo entrenamiento, pero la prueba solo ve el 80 % de los casos de las últimas 4 semanas
    late = split(history(names, cases, report=0.8), 2023, 2024)
    delayed = {name: evaluate(late, name, s) for name, s in scores(train, late).items()}

    # la página pública muestra departamentos completos (con sus distritos): los modelos
    # entrenados igual se prueban sumando los casos así
    whole = split(history(*aggregate(series, departamento)), 2023, 2024)
    by_department = scores(train, whole)

    every = split(table, 2013, 2024)
    now = current_rows(names, cases, pd.read_csv(
        paths.raw / "boletin" / "boletin_2026_se47_tabla13.csv"), year, cut_week)  # fmt: skip
    if chosen in MODELOS:
        model = MODELOS[chosen]().fit(every[VARIABLES], every["brote"])
        now["probabilidad"] = model.predict_proba(now[VARIABLES])[:, 1].round(3)
    else:
        raise ValueError("Ganó una regla simple: no hay probabilidades que mostrar.")

    now["situacion_ins"] = [
        "Por encima" if n in INS_ENCIMA else "Alerta" if n in INS_ALERTA else "Dentro"
        for n in now["entidad"]
    ]
    agree = int(((now["situacion_ins"] == "Por encima") == (now["en_brote_hoy"] == 1)).sum())
    cut = week_start_date(year, cut_week) + timedelta(days=6)
    summary = {
        "coincide_con_ins": agree,
        "datos_hasta": cut.isoformat(),
        "aviso_desde": (cut + timedelta(days=1)).isoformat(),
        "aviso_hasta": (cut + timedelta(days=28)).isoformat(),
        "territorios": len(names),
        "elegido": chosen,
        "frecuencia_brote_prueba": round(float(test["brote"].mean()), 3),
        "desarrollo_2022": rounded(development),
        "prueba_2023_2024": rounded(results),
        "prueba_con_retraso": rounded(delayed),
        "prueba_departamentos_completos": rounded(
            {name: evaluate(whole, name, s) for name, s in by_department.items()}
        ),
        "calibracion": calibration(test["brote"].to_numpy(), tested[chosen]),
        "brier": round(float(brier_score_loss(test["brote"], tested[chosen])), 4),
    }
    out = paths.gold / "actual"
    out.mkdir(parents=True, exist_ok=True)
    # lo que habría dicho cada semana de la prueba, para compararlo con lo que pasó
    past = whole[["entidad", "ano", "semana", "casos_recientes", "limite", "casos_proximas_4",
                  "brote"]].assign(probabilidad=by_department[chosen].round(3))  # fmt: skip
    past.to_csv(out / "probabilidades_departamento.csv", index=False)
    (out / "metricas_actual.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    columns = ["entidad", "casos_anteriores", "casos_recientes", "limite", "en_brote_hoy",
               "probabilidad", "situacion_ins"]  # fmt: skip
    now[columns].sort_values("probabilidad", ascending=False).to_csv(
        out / "probabilidades_actual.csv", index=False
    )
    write_report(out / "informe_actual.md", summary)
    return summary


def write_report(path: Path, summary: dict) -> None:
    report = [
        "# Brote de dengue por departamento: aviso actual",
        "",
        "Generado por `python -m dengue_ruta.models.actual`.",
        "",
        f"- Datos del boletín hasta {summary['datos_hasta']}; avisa del "
        f"{summary['aviso_desde']} al {summary['aviso_hasta']}.",
        f"- {summary['territorios']} territorios. Elegido con 2022: **{summary['elegido']}**.",
        f"- Brote en {summary['frecuencia_brote_prueba']:.0%} de la prueba 2023-2024.",
        "- Lo esperado: 5 años que terminan dos años antes (en 2026, 2020-2024; falta 2025), "
        "sin el más alto de los cinco.",
        f"- La situación actual coincide con la del INS en {summary['coincide_con_ins']} de "
        f"{summary['territorios']} territorios. La regla de descartar el año más alto se eligió "
        "con esa comparación.",
        "- Las cifras de 2026 son preliminares.",
        "",
        "## Desarrollo (2022)",
        "",
        *markdown(summary["desarrollo_2022"]),
        "",
        "## Prueba (2023-2024)",
        "",
        *markdown(summary["prueba_2023_2024"]),
        "",
        "## La misma prueba por departamento completo (página Riesgo en mi zona)",
        "",
        *markdown(summary["prueba_departamentos_completos"]),
        "",
        "## Prueba si falta por reportar el 20 % de las últimas 4 semanas",
        "",
        *markdown(summary["prueba_con_retraso"]),
        "",
        "## ¿La probabilidad es creíble?",
        "",
        *markdown(summary["calibracion"]),
    ]
    path.write_text("\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run(Paths())
    out = Paths().gold / "actual"
    print((out / "informe_actual.md").read_text(encoding="utf-8"))
    print((out / "probabilidades_actual.csv").read_text(encoding="utf-8"))
