"""Utilidades compartidas: regla de selección y tablas en Markdown."""

from __future__ import annotations

from collections.abc import Mapping, Sequence


def simplest_within(
    scores: Mapping[str, float],
    order: Sequence[str],
    *,
    tolerance: float,
    higher_is_better: bool,
) -> str:
    """El primer modelo de ``order`` (del más simple al más complejo) cercano al mejor."""
    best = max(scores.values()) if higher_is_better else min(scores.values())
    for name in order:
        if name in scores and abs(scores[name] - best) <= tolerance:
            return name
    raise ValueError("Ningún modelo de 'order' está en 'scores'.")


def markdown(rows: Sequence[Mapping[str, object]]) -> list[str]:
    header = list(rows[0])
    return [
        "| " + " | ".join(header) + " |",
        "|" + " --- |" * len(header),
        *("| " + " | ".join(str(row[column]) for column in header) + " |" for row in rows),
    ]
