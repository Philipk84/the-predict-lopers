"""Chequeos de calidad y publicación de una tabla oro con su reporte."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import duckdb

from dengue_ruta.warehouse import count


@dataclass(frozen=True)
class Check:
    nombre: str
    ok: bool
    detalle: str
    critico: bool = True

    def __str__(self) -> str:
        estado = "OK   " if self.ok else ("ERROR" if self.critico else "AVISO")
        return f"[{estado}] {self.nombre}: {self.detalle}"


def has_errors(checks: Sequence[Check]) -> bool:
    return any(check.critico and not check.ok for check in checks)


def markdown_table(con: duckdb.DuckDBPyConnection, sql: str) -> list[str]:
    result = con.execute(sql)
    header = [column[0] for column in result.description]
    rows = result.fetchall()
    return [
        "| " + " | ".join(header) + " |",
        "|" + " --- |" * len(header),
        *("| " + " | ".join(str(value) for value in row) + " |" for row in rows),
    ]


def publish(
    con: duckdb.DuckDBPyConnection,
    *,
    table: str,
    output: Path,
    report: Path,
    inputs: dict[str, int],
    checks: list[Check],
    decisions: Sequence[str],
    sections: dict[str, str] | None = None,
) -> list[Check]:
    """Si no hay errores críticos, exporta la tabla oro y escribe su reporte.

    ``sections`` asocia un título con la consulta cuyo resultado se muestra.
    """
    if has_errors(checks):
        return checks
    output.parent.mkdir(parents=True, exist_ok=True)
    con.sql(f"SELECT * FROM {table}").pl().write_csv(output)

    columns = [row[0] for row in con.execute(f"DESCRIBE {table}").fetchall()]
    lines = [f"# Calidad: `{table}`", "", "Generado por `dengue-ruta run`.", ""]
    lines += ["## Filas", "", "| Tabla | Filas |", "| --- | ---: |"]
    lines += [f"| `{name}` (entrada) | {rows} |" for name, rows in inputs.items()]
    lines += [f"| `{table}` (salida) | {count(con, f'SELECT count(*) FROM {table}')} |", ""]
    lines += ["## Faltantes por campo", "", "| Campo | Vacíos |", "| --- | ---: |"]
    lines += [
        f"| `{c}` | {count(con, f'SELECT count(*) FROM {table} WHERE {c} IS NULL')} |"
        for c in columns
    ]
    for title, sql in (sections or {}).items():
        lines += ["", f"## {title}", "", *markdown_table(con, sql)]
    lines += ["", "## Chequeos", "", "```text", *map(str, checks), "```"]
    lines += ["", "## Decisiones de limpieza", "", *(f"- {d}" for d in decisions), ""]
    report.write_text("\n".join(lines), encoding="utf-8")
    return checks
