"""Reglas de orientación. Son de DEMOSTRACIÓN y deben revisarse con personal de salud.

Señales de alarma basadas en la ficha de dengue de la OMS:
https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue
Una respuesta ``None`` significa "No sé" y nunca equivale a "No".
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

URGENCIAS = "urgencias"
PRIORITARIA = "prioritaria"
CASA = "casa"

SENALES_ALARMA = {
    "dolor_abdominal": "Dolor abdominal intenso",
    "vomito_persistente": "Vómito persistente",
    "sangrado": "Sangrado de encías o nariz, o sangre en el vómito o las heces",
    "dificultad_respirar": "Respiración rápida o dificultad para respirar",
    "somnolencia_inquietud": "Mucho cansancio, somnolencia o inquietud",
    "piel_fria": "Piel pálida y fría, o desmayo",
    "sed_intensa": "Sed muy intensa o debilidad marcada",
}
SINTOMAS = {
    "dolor_cabeza": "Dolor de cabeza",
    "dolor_ojos": "Dolor detrás de los ojos",
    "dolor_muscular": "Dolor muscular o en las articulaciones",
    "nauseas": "Náuseas",
    "erupcion": "Erupción en la piel",
}
RIESGOS = {
    "embarazo": "Embarazo",
    "enfermedad_cronica": "Enfermedad crónica (diabetes, hipertensión, renal u otra)",
}


@dataclass(frozen=True)
class Orientacion:
    ruta: str
    titulo: str
    motivos: tuple[str, ...]


def orientar(
    *,
    edad: int | None,
    dias_sintomas: int | None,
    temperatura: float | None,
    respuestas: Mapping[str, bool | None],
) -> Orientacion:
    alarmas = tuple(texto for clave, texto in SENALES_ALARMA.items() if respuestas.get(clave))
    if alarmas:
        return Orientacion(URGENCIAS, "Acuda a urgencias ahora", alarmas)

    motivos = []
    if any(respuestas.get(clave) is None for clave in (*SENALES_ALARMA, *RIESGOS)):
        motivos.append("Faltan respuestas sobre señales de alarma o factores de riesgo")
    if edad is None or dias_sintomas is None:
        motivos.append("Falta la edad o los días de síntomas")
    if edad is not None and (edad < 18 or edad >= 65):
        motivos.append("La edad requiere valoración profesional")
    motivos += [texto for clave, texto in RIESGOS.items() if respuestas.get(clave)]
    if temperatura is None:
        motivos.append("No hay temperatura medida")
    elif temperatura >= 38.0:
        motivos.append("Fiebre de 38 °C o más")
    if dias_sintomas is not None and dias_sintomas >= 3:
        motivos.append("Tres o más días de síntomas: vigile la etapa en que baja la fiebre")
    if motivos:
        return Orientacion(PRIORITARIA, "Busque una valoración prioritaria", tuple(motivos))

    return Orientacion(
        CASA,
        "Cuidado y seguimiento en casa",
        ("No reportó señales de alarma ni factores de riesgo",),
    )
