"""Bodega DuckDB con capas bronce (tal como llega), plata (limpio) y oro (listo para usar)."""

from __future__ import annotations

from pathlib import Path

import duckdb

SCHEMAS = ("bronze", "silver", "gold")


def connect(path: Path | None = None) -> duckdb.DuckDBPyConnection:
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path) if path else ":memory:")
    for schema in SCHEMAS:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    return con


def count(con: duckdb.DuckDBPyConnection, sql: str) -> int:
    """Primer valor de una consulta de conteo."""
    return con.execute(sql).fetchall()[0][0] or 0


def load_csv(
    con: duckdb.DuckDBPyConnection, table: str, path: Path, columns: tuple[str, ...]
) -> int:
    """Carga un CSV como texto. Si no existe, crea la tabla vacía con las mismas columnas.

    ``table`` y ``columns`` son constantes del código, nunca entrada de usuarios.
    """
    if path.is_file():
        con.execute(
            f"CREATE OR REPLACE TABLE {table} AS "
            "SELECT * FROM read_csv(?, all_varchar = true, header = true)",
            [str(path)],
        )
    else:
        definition = ", ".join(f"{column} VARCHAR" for column in columns)
        con.execute(f"CREATE OR REPLACE TABLE {table} ({definition})")
    return count(con, f"SELECT count(*) FROM {table}")


def run_sql(con: duckdb.DuckDBPyConnection, sql_directory: Path, part: str) -> None:
    """Ejecuta las macros y los .sql de una parte en orden alfabético."""
    for file in (sql_directory / "macros.sql", *sorted((sql_directory / part).glob("*.sql"))):
        con.execute(file.read_text(encoding="utf-8"))
