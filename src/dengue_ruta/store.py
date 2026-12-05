"""Preavisos ficticios en SQLite. No se guardan nombres, documentos ni direcciones."""

from __future__ import annotations

import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dengue_ruta.triage import PRIORIDAD

BOGOTA = timezone(timedelta(hours=-5))
IPS_DEMO = "IPS Demostración Cali"
FRANJAS = ("En las próximas 2 horas", "Entre 2 y 4 horas", "Entre 4 y 8 horas")
ESTADOS = ("enviado", "recibido", "llegó", "no llegó")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS preavisos_demo (
    codigo TEXT PRIMARY KEY,
    ips TEXT NOT NULL,
    hora_aviso TEXT NOT NULL,
    franja TEXT NOT NULL,
    prioridad TEXT NOT NULL,
    motivos TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'enviado'
)
"""


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute(_SCHEMA)
    return con


def crear_preaviso(path: Path, *, franja: str, prioridad: str, motivos: str) -> str:
    if franja not in FRANJAS:
        raise ValueError(f"Franja desconocida: {franja!r}")
    codigo = secrets.token_hex(3).upper()
    hora = datetime.now(BOGOTA).isoformat(timespec="minutes")
    with closing(_connect(path)) as con, con:
        con.execute(
            "INSERT INTO preavisos_demo (codigo, ips, hora_aviso, franja, prioridad, motivos) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (codigo, IPS_DEMO, hora, franja, prioridad, motivos),
        )
    return codigo


def listar_preavisos(path: Path) -> list[dict]:
    """Grupo C primero (C, B2, B1, A) y, dentro de cada grupo, la franja más próxima."""
    with closing(_connect(path)) as con:
        rows = [dict(row) for row in con.execute("SELECT * FROM preavisos_demo")]
    orden = {grupo: i for i, grupo in enumerate(PRIORIDAD)}
    return sorted(
        rows,
        key=lambda r: (orden.get(r["prioridad"], 9), FRANJAS.index(r["franja"]), r["hora_aviso"]),
    )


def cambiar_estado(path: Path, codigo: str, estado: str) -> None:
    if estado not in ESTADOS:
        raise ValueError(f"Estado desconocido: {estado!r}")
    with closing(_connect(path)) as con, con:
        con.execute("UPDATE preavisos_demo SET estado = ? WHERE codigo = ?", (estado, codigo))
