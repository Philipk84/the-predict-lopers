"""¿Qué habría pasado en 2026? El aviso por departamento frente a lo que ocurrió después.

Se hace el aviso con lo que traía el boletín en su momento (39 y 43) y se compara con los casos
que el boletín 47 informa para esas semanas. El modelo se entrena con 2013-2024: no ve 2026.

Dos advertencias:

- La regla "descartar el año más alto" de lo esperado se eligió mirando la semana 46 de 2026,
  que cae dentro del segundo periodo validado.
- Las cifras de 2026 son preliminares y cambian entre un boletín y otro. Por eso las semanas
  39-42 se comparan también con la primera cifra que se publicó (boletín 43).

Uso: python -m dengue_ruta.models.validacion_2026
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pandas as pd

from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as datos
from dengue_ruta.models import actual
from dengue_ruta.models.brote import MODELOS, SIMPLES
from dengue_ruta.models.common import markdown
from dengue_ruta.weeks import week_start_date

ANO = 2026
#: boletín del aviso, última semana con datos y columna del boletín 47 con lo que pasó después
PRUEBAS = ((39, 38, "casos_se39_42"), (43, 42, "casos_se43_46"))


def count(y: pd.Series, flag: pd.Series) -> dict:
    """Conteos y medidas de un aviso sí/no."""
    hit, warned, real = int((y & flag).sum()), int(flag.sum()), int(y.sum())
    precision = hit / warned if warned else 0.0
    recall = hit / real if real else 0.0
    return {
        "avisos": warned,
        "cumplidos": hit,
        "brotes": real,
        "escapados": real - hit,
        "precision": round(precision, 3),
        "sensibilidad": round(recall, 3),
        "f1": round(2 * precision * recall / (precision + recall), 3) if hit else 0.0,
        "exactitud": round(float((y == flag).mean()), 3),
    }


def summarize(rows: pd.DataFrame, chosen: str) -> list[dict]:
    """Modelo y reglas simples, en todos los casos y solo en los que no estaban en brote."""
    y, new = rows["brote"] == 1, rows["en_brote_hoy"] == 0
    flags = {chosen: rows["probabilidad"] >= 0.5}
    flags |= {name: rows[name] > 0 for name in SIMPLES}
    out = []
    for name, flag in flags.items():
        out.append({"alternativa": name, "casos": "todos", **count(y, flag)})
        out.append({"alternativa": name, "casos": "no estaban en brote",
                    **count(y[new], flag[new])})  # fmt: skip
    return sorted(out, key=lambda row: row["casos"], reverse=True)


def run(paths: Paths) -> dict:
    series, _ = datos.load(paths.raw)
    names, cases = actual.aggregate(series)
    metrics = json.loads((paths.gold / "actual" / "metricas_actual.json").read_text("utf-8"))
    chosen = metrics["elegido"]
    every = actual.split(actual.history(names, cases), 2013, 2024)
    model = MODELOS[chosen]().fit(every[actual.VARIABLES], every["brote"])

    folder = paths.raw / "boletin"
    later = pd.read_csv(folder / "boletin_2026_se47_tabla13.csv").set_index("entidad")
    blocks = []
    for number, cut_week, column in PRUEBAS:
        bulletin = pd.read_csv(folder / f"boletin_2026_se{number}_casos.csv").rename(
            columns={"casos_anteriores": "casos_se39_42", "casos_recientes": "casos_se43_46"}
        )  # nombres que espera current_rows: periodo anterior y último
        rows = actual.current_rows(names, cases, bulletin, ANO, cut_week)
        rows["probabilidad"] = model.predict_proba(rows[actual.VARIABLES])[:, 1].round(3)
        for name, variable in SIMPLES.items():
            rows[name] = rows[variable]
        rows["casos_despues"] = later.loc[names, column].to_numpy()
        happened = (rows["casos_despues"] > rows["limite"]) & (
            rows["casos_despues"] >= datos.MIN_BROTE
        )
        rows["brote"] = happened.astype(int)
        cut = week_start_date(ANO, cut_week) + timedelta(days=6)
        rows["boletin"] = number
        rows["desde"] = (cut + timedelta(days=1)).isoformat()
        rows["hasta"] = (cut + timedelta(days=28)).isoformat()
        blocks.append(rows)
    table = pd.concat(blocks, ignore_index=True)

    # las mismas semanas 39-42 con la primera cifra publicada, antes de que el INS la corrigiera
    first = table[table["boletin"] == 39].copy()
    published = pd.read_csv(folder / "boletin_2026_se43_casos.csv").set_index("entidad")
    cases_then = published.loc[first["entidad"], "casos_recientes"].to_numpy()
    first["brote"] = ((cases_then > first["limite"]) & (cases_then >= datos.MIN_BROTE)).astype(int)
    revision = {
        "semanas_39_42_primera_publicacion": int(published.loc[names, "casos_recientes"].sum()),
        "semanas_39_42_boletin_47": int(later.loc[names, "casos_se39_42"].sum()),
        "boletin_39_con_la_primera_cifra": summarize(first, chosen),
    }

    summary = {
        "revision_de_cifras": revision,
        "modelo": chosen,
        "predicciones": len(table),
        "frecuencia_brote": round(float(table["brote"].mean()), 3),
        "total": summarize(table, chosen),
        "por_boletin": {
            str(number): summarize(table[table["boletin"] == number], chosen)
            for number, _, _ in PRUEBAS
        },
    }
    out = paths.gold / "actual"
    columns = ["boletin", "desde", "hasta", "entidad", "casos_recientes", "limite",
               "en_brote_hoy", "probabilidad", "casos_despues", "brote"]  # fmt: skip
    table[columns].to_csv(out / "validacion_2026.csv", index=False)
    (out / "metricas_validacion_2026.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    write_report(out / "informe_validacion_2026.md", summary, table)
    return summary


def write_report(path: Path, summary: dict, table: pd.DataFrame) -> None:
    wrong = table[(table["probabilidad"] >= 0.5) != (table["brote"] == 1)]
    errors = [
        {
            "boletin": row.boletin,
            "entidad": row.entidad,
            "probabilidad": row.probabilidad,
            "casos_despues": row.casos_despues,
            "limite": row.limite,
            "error": "aviso sin brote" if row.brote == 0 else "brote sin aviso",
        }
        for row in wrong.itertuples()
    ]
    report = [
        "# Validación con 2026 del aviso por departamento",
        "",
        "Generado por `python -m dengue_ruta.models.validacion_2026`.",
        "",
        f"- {summary['predicciones']} predicciones (37 territorios, boletines 39 y 43 de 2026).",
        f"- Hubo brote en {summary['frecuencia_brote']:.0%} de ellas.",
        "- El modelo se entrenó con 2013-2024; los casos de lo que pasó salen del boletín 47.",
        "- La regla de descartar el año más alto se eligió mirando la semana 46 de 2026.",
        "- Cifras preliminares del INS.",
        "",
        "## Total",
        "",
        *markdown(summary["total"]),
    ]
    for number, rows in summary["por_boletin"].items():
        report += ["", f"## Aviso con el boletín {number}", "", *markdown(rows)]
    revision = summary["revision_de_cifras"]
    report += [
        "",
        "## Cuánto cambia con las correcciones del INS",
        "",
        f"Semanas 39-42, en los 37 territorios: {revision['semanas_39_42_primera_publicacion']} "
        f"casos en el boletín 43 y {revision['semanas_39_42_boletin_47']} en el 47. El mismo aviso "
        "del boletín 39, comparado con la primera cifra:",
        "",
        *markdown(revision["boletin_39_con_la_primera_cifra"]),
        "",
        "Las semanas 43-46 solo tienen todavía la primera cifra: su resultado puede cambiar.",
    ]
    report += ["", "## Dónde falló el modelo (cifras del boletín 47)", "", *markdown(errors)]
    path.write_text("\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run(Paths())
    print((Paths().gold / "actual" / "informe_validacion_2026.md").read_text(encoding="utf-8"))
