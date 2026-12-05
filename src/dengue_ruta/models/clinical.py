"""Modelo A (experimental): ¿tiene dengue? con respuestas de una encuesta en línea.

Este puntaje nunca cambia la ruta que dan las reglas de seguridad (triage.py).

Protocolo (fijado antes de mirar la prueba):
- 25 % de las personas se aparta como prueba, estratificado por fuente y clase.
- Con el 75 % restante: validación cruzada 5 x 3 para comparar por AUC.
- Elección: el modelo más simple cuyo AUC esté a menos de 0.01 del mejor.
- Se reportan dos cortes: 0.5 y el más alto con sensibilidad >= 0.90 en desarrollo.
- Referencias: no usar información, y la regla de dos criterios inspirada en la OMS 2009.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import (
    GridSearchCV,
    RepeatedStratifiedKFold,
    StratifiedKFold,
    train_test_split,
)
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from dengue_ruta.datos import dengue
from dengue_ruta.models.common import markdown, simplest_within

FEATURES = dengue.FEATURES

MAYORIA = "sin_informacion"
REGLA = "regla_oms_simplificada"
#: Del más simple al más complejo.
ORDEN = ("bayes_ingenuo", "logistica", "arbol", "vecinos_knn", "bosque", "boosting")
TOLERANCIA_AUC = 0.01
SENSIBILIDAD_MINIMA = 0.90
SEMILLA = 42


def evaluate_binary(real: Sequence[int], predicted: Sequence[int]) -> dict[str, float | int]:
    """Exactitud, sensibilidad, especificidad y matriz de confusión (1 = dengue)."""
    pairs = list(zip(real, predicted, strict=True))
    tp = sum(r == 1 and p == 1 for r, p in pairs)
    tn = sum(r == 0 and p == 0 for r, p in pairs)
    fp = sum(r == 0 and p == 1 for r, p in pairs)
    fn = sum(r == 1 and p == 0 for r, p in pairs)
    return {
        "vp": tp,
        "vn": tn,
        "fp": fp,
        "fn": fn,
        "exactitud": (tp + tn) / len(pairs) if pairs else float("nan"),
        "sensibilidad": tp / (tp + fn) if tp + fn else float("nan"),
        "especificidad": tn / (tn + fp) if tn + fp else float("nan"),
    }


def who_rule_score(x: pd.DataFrame) -> pd.Series:
    """Criterios presentes (0 a 3) entre los que se pueden preguntar.

    No es la definición completa de la OMS: faltan petequias, torniquete y leucopenia.
    """
    groups = (
        ("nauseas", "vomito"),
        ("erupcion",),
        ("dolor_cabeza", "dolor_ojos", "dolor_muscular"),
    )
    return sum(x[list(group)].max(axis=1) for group in groups)


def build_model(name: str, *, jobs: int = -1):
    """Cada modelo ajusta sus parámetros solo con los datos que recibe."""

    def search(estimator, grid):
        return GridSearchCV(
            estimator,
            grid,
            scoring="roc_auc",
            cv=StratifiedKFold(5, shuffle=True, random_state=SEMILLA),
            n_jobs=jobs,
        )

    if name == "bayes_ingenuo":
        return GaussianNB()
    if name == "logistica":
        return make_pipeline(
            StandardScaler(), search(LogisticRegression(max_iter=5000), {"C": [0.01, 0.1, 1.0]})
        )
    if name == "arbol":
        return search(
            DecisionTreeClassifier(random_state=SEMILLA),
            {"max_depth": [3, 4, 6], "min_samples_leaf": [25, 75]},
        )
    if name == "vecinos_knn":
        return make_pipeline(
            StandardScaler(), search(KNeighborsClassifier(), {"n_neighbors": [25, 75, 151]})
        )
    if name == "bosque":
        return search(
            RandomForestClassifier(n_estimators=200, random_state=SEMILLA),
            {"min_samples_leaf": [10, 30, 75]},
        )
    return search(
        HistGradientBoostingClassifier(random_state=SEMILLA, early_stopping=False),
        {"learning_rate": [0.02, 0.05], "max_leaf_nodes": [7, 15], "max_iter": [100, 200]},
    )


def cross_validate(x: pd.DataFrame, y: pd.Series, name: str) -> tuple[np.ndarray, np.ndarray]:
    """AUC de cada partición y probabilidad fuera de muestra promedio por persona."""
    folds = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEMILLA)
    scores, total, times = [], np.zeros(len(y)), np.zeros(len(y))
    for train, test in folds.split(x, y):
        model = build_model(name).fit(x.iloc[train], y.iloc[train])
        probability = model.predict_proba(x.iloc[test])[:, 1]
        scores.append(roc_auc_score(y.iloc[test], probability))
        total[test] += probability
        times[test] += 1
    return np.array(scores), total / times


def threshold_for_sensitivity(y: pd.Series, probability: np.ndarray, target: float) -> float:
    """El umbral más alto que todavía detecta al menos ``target`` de los positivos."""
    positives = np.sort(probability[y.to_numpy() == 1])[::-1]
    return float(positives[int(np.ceil(target * len(positives))) - 1])


def bootstrap_interval(y: np.ndarray, score: np.ndarray, other: np.ndarray | None = None) -> str:
    """Intervalo del 95 % del AUC, o de la diferencia ``score - other`` si se da ``other``."""
    rng = np.random.default_rng(0)
    values = []
    while len(values) < 2000:
        index = rng.integers(0, len(y), len(y))
        if len(np.unique(y[index])) == 2:
            value = roc_auc_score(y[index], score[index])
            if other is not None:
                value -= roc_auc_score(y[index], other[index])
            values.append(value)
    low, high = np.percentile(values, [2.5, 97.5])
    return f"{low:.3f} a {high:.3f}"


def _rounded(values: dict, *keys: str) -> dict:
    return {key: round(values[key], 3) for key in keys}


def _test_row(y: pd.Series, score: np.ndarray, cut: float, high: float) -> dict[str, object]:
    real = y.tolist()
    normal = evaluate_binary(real, (score >= cut).astype(int).tolist())
    sensitive = evaluate_binary(real, (score >= high).astype(int).tolist())
    return {
        "auc": round(float(roc_auc_score(y, score)), 3),
        "ic95_auc": bootstrap_interval(y.to_numpy(), score),
        **_rounded(normal, "exactitud", "sensibilidad", "especificidad"),
        "sens_corte_alto": round(sensitive["sensibilidad"], 3),
        "espec_corte_alto": round(sensitive["especificidad"], 3),
    }


def _groups(rows: pd.DataFrame) -> dict[str, pd.Series]:
    brasil = rows["origen"] == "brasil"
    return {
        "Brasil": brasil,
        "Malasia": ~brasil,
        "Brasil, solo pruebas PCR": rows["confirmacion"].str.startswith("pcr"),
        "18 a 39 años": rows["edad"] < 40,
        "40 años o más": rows["edad"] >= 40,
        "0 a 2 días de síntomas": rows["dias_sintomas"] <= 2,
        "3 días o más": rows["dias_sintomas"] >= 3,
        "con fiebre": rows["fiebre"] == 1,
        "sin fiebre": rows["fiebre"] == 0,
    }


def evaluate(data: pd.DataFrame) -> dict:
    features = list(FEATURES)
    strata = data["origen"] + "-" + data[dengue.ETIQUETA].astype(str)
    dev, test_rows = train_test_split(data, test_size=0.25, stratify=strata, random_state=SEMILLA)
    x_dev, y_dev = dev[features], dev[dengue.ETIQUETA]
    x_test, y_test = test_rows[features], test_rows[dengue.ETIQUETA]

    development, thresholds, test, scores_test, models = {}, {}, {}, {}, {}
    for name in ORDEN:
        scores, probability = cross_validate(x_dev, y_dev, name)
        thresholds[name] = threshold_for_sensitivity(y_dev, probability, SENSIBILIDAD_MINIMA)
        normal = evaluate_binary(y_dev.tolist(), (probability >= 0.5).astype(int).tolist())
        development[name] = {
            "auc": round(float(scores.mean()), 3),
            "desviacion": round(float(scores.std()), 3),
            "exactitud": round(normal["exactitud"], 3),
        }
        models[name] = build_model(name).fit(x_dev, y_dev)
        scores_test[name] = models[name].predict_proba(x_test)[:, 1]
        test[name] = _test_row(y_test, scores_test[name], 0.5, thresholds[name])

    selected = simplest_within(
        {name: values["auc"] for name, values in development.items()},
        ORDEN,
        tolerance=TOLERANCIA_AUC,
        higher_is_better=True,
    )

    # Referencias: no se entrenan con las variables.
    constant = np.full(len(y_test), y_dev.mean())
    test[MAYORIA] = _test_row(y_test, constant, 0.5, 0.0)
    rule = who_rule_score(x_test).to_numpy(dtype=float)
    scores_test[REGLA] = rule
    test[REGLA] = _test_row(y_test, rule, 2, 1)

    differences = [
        {
            "frente a": name,
            "diferencia de AUC": round(
                test[selected]["auc"] - test[name]["auc"], 3
            ),
            "ic95": bootstrap_interval(y_test.to_numpy(), scores_test[selected], other),
        }
        for name, other in scores_test.items()
        if name != selected
    ]

    # Dónde falla el elegido.
    score = scores_test[selected]
    failures = []
    for group, mask in _groups(test_rows).items():
        mask = mask.to_numpy()
        values = evaluate_binary(
            y_test[mask].tolist(), (score[mask] >= 0.5).astype(int).tolist()
        )
        failures.append(
            {
                "grupo": group,
                "personas": int(mask.sum()),
                "auc": round(float(roc_auc_score(y_test[mask], score[mask])), 3),
                **_rounded(values, "sensibilidad", "especificidad"),
            }
        )

    # ¿Lo aprendido en un país sirve en otro? Se entrena solo con Brasil y se prueba en Malasia.
    brazil = dev[dev["origen"] == "brasil"]
    malaysia = data[data["origen"] == "malasia"]
    external = build_model(selected).fit(brazil[features], brazil[dengue.ETIQUETA])
    external_score = external.predict_proba(malaysia[features])[:, 1]
    external_y = malaysia[dengue.ETIQUETA].to_numpy()

    importance = permutation_importance(
        models[selected], x_test, y_test, scoring="roc_auc", n_repeats=20, random_state=SEMILLA
    )

    return {
        "personas": {
            "total": len(data),
            "desarrollo": len(dev),
            "prueba": len(test_rows),
            "con_dengue": int(data[dengue.ETIQUETA].sum()),
            "por_origen": {k: int(v) for k, v in data["origen"].value_counts().items()},
        },
        "variables": features,
        "criterio_seleccion": "el modelo más simple a menos de 0.01 del mejor AUC de desarrollo",
        "modelo_seleccionado": selected,
        "umbral_alta_sensibilidad": round(thresholds[selected], 3),
        "desarrollo": development,
        "prueba": test,
        "diferencias_del_elegido": differences,
        "fallas_del_elegido": failures,
        "entrenado_en_brasil_probado_en_malasia": {
            "auc": round(float(roc_auc_score(external_y, external_score)), 3),
            "ic95_auc": bootstrap_interval(external_y, external_score),
        },
        "importancia": {
            name: round(float(value), 4)
            for name, value in sorted(
                zip(features, importance.importances_mean, strict=True), key=lambda item: -item[1]
            )
        },
    }


def report(summary: dict) -> str:
    people, selected = summary["personas"], summary["modelo_seleccionado"]
    external = summary["entrenado_en_brasil_probado_en_malasia"]
    lines = ["# Modelo A: ¿tiene dengue? (experimental)", "",
             "Generado por `dengue-ruta clinical`.", "",
             f"- Personas: {people['total']} ({people['por_origen']}); "
             f"{people['con_dengue']} con dengue.",
             f"- {people['desarrollo']} de desarrollo y {people['prueba']} de prueba.",
             f"- Variables: {', '.join(summary['variables'])}.",
             f"- Elección: {summary['criterio_seleccion']}.",
             f"- Elegido: **{selected}** (corte de alta sensibilidad "
             f"{summary['umbral_alta_sensibilidad']}).", ""]
    lines += ["## Desarrollo (validación cruzada)", ""]
    lines += markdown([
        {"modelo": n, "AUC": v["auc"], "desviación": v["desviacion"],
         "exactitud (corte 0.5)": v["exactitud"]}
        for n, v in summary["desarrollo"].items()
    ])
    lines += ["", "## Prueba (personas nunca usadas para elegir)", "",
              "`exactitud`, `sensibilidad` y `especificidad` usan el corte 0.5 (en la regla, "
              "2 criterios).", "Las columnas `corte_alto` buscan no dejar pasar casos.", ""]
    lines += markdown([{"modelo": n, **v} for n, v in summary["prueba"].items()])
    lines += ["", f"## {selected} comparado con los demás (prueba)", ""]
    lines += markdown(summary["diferencias_del_elegido"])
    lines += ["", f"## Dónde falla {selected} (prueba, corte 0.5)", ""]
    lines += markdown(summary["fallas_del_elegido"])
    lines += ["", "## Entrenado solo con Brasil y probado en Malasia", "",
              f"AUC {external['auc']} (IC 95 %: {external['ic95_auc']})."]
    lines += ["", "## Qué variables pesan (cuánto cae el AUC al desordenarlas)", ""]
    lines += markdown([{"variable": k, "caida": v} for k, v in summary["importancia"].items()])
    return "\n".join([*lines, ""])


def run(gold: Path) -> dict:
    summary = evaluate(dengue.load_training(gold))
    (gold / "metricas_clinico.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (gold / "informe_clinico.md").write_text(report(summary), encoding="utf-8")
    return summary
