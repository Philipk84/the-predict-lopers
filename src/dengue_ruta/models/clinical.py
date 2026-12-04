"""Modelo A (experimental): compatibilidad con dengue en adultos con fiebre.

PENDIENTE (persona 3): con datos.clinica.load_training, comparar una referencia simple
con regresión logística y un árbol pequeño, y guardar las métricas.
Este puntaje nunca cambia la ruta que dan las reglas de seguridad (triage.py).
"""

from __future__ import annotations

from collections.abc import Sequence


def evaluate_binary(real: Sequence[int], predicted: Sequence[int]) -> dict[str, float | int]:
    """Sensibilidad, especificidad y matriz de confusión (1 = dengue)."""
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
        "sensibilidad": tp / (tp + fn) if tp + fn else float("nan"),
        "especificidad": tn / (tn + fp) if tn + fp else float("nan"),
    }
