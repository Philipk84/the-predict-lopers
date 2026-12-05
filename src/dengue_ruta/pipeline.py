"""Orquesta las partes: casos, clima, clinica, dengue y union."""

from __future__ import annotations

from dengue_ruta import warehouse
from dengue_ruta.config import Paths
from dengue_ruta.datos import casos, clima, clinica, dengue, union
from dengue_ruta.quality import Check, has_errors

PARTS = {"casos": casos.run, "clima": clima.run, "clinica": clinica.run,
         "dengue": dengue.run, "union": union.run}


def run(paths: Paths, part: str = "todo", *, database: bool = True) -> dict[str, list[Check]]:
    """Ejecuta una parte o todas. En "todo" se omiten las partes sin datos descargados."""
    if part == "todo":
        names = list(PARTS)
        if not (paths.clinica / "dengue-data-05.xls").is_file():
            names.remove("clinica")
        if "clinica" not in names or not dengue.ruta_brasil(paths).is_file():
            names.remove("dengue")
    else:
        names = [part]
    con = warehouse.connect(paths.bodega if database else None)
    try:
        results: dict[str, list[Check]] = {}
        for name in names:
            results[name] = PARTS[name](paths, con)
            if has_errors(results[name]):
                break
        return results
    finally:
        con.close()
