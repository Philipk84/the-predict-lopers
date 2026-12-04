"""Utilidades de descarga: reintentos, CSV y registro de procedencia."""

from __future__ import annotations

import csv
import json
import time
import urllib.parse
import urllib.request
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path


def fetch(url: str, params: dict[str, str] | None = None, *, retries: int = 3) -> bytes:
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(url, timeout=300) as response:
                return response.read()
        except OSError:
            if attempt == retries:
                raise
            time.sleep(5 * attempt)
    raise ValueError("retries debe ser mayor que 0")


def write_csv(path: Path, columns: Iterable[str], rows: Iterable[dict]) -> int:
    rows = list(rows)
    if not rows:
        raise ValueError(f"La fuente no devolvió filas; no se reemplaza {path.name}.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(columns), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def record_source(path: Path, url: str, params: dict, rows: int | None) -> None:
    """Guarda URL, parámetros y fecha de descarga junto al archivo."""
    metadata = {
        "url": url,
        "parametros": params,
        "descargado_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "filas": rows,
    }
    path.with_suffix(".fuente.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
