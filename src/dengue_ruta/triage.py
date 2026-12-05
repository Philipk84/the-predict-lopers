"""Árbol de decisión para quien ya sabe que tiene dengue: grupos C, B2, B1 y A.

Fuente: OPS. Dengue: guías para la atención de enfermos en la Región de las Américas. 2.ª ed.
Washington, DC, 2016 (ISBN 978-92-75-31890-4). Las páginas citadas son las impresas.

Son reglas fijas, no un modelo entrenado, y deben revisarse con personal de salud. Una respuesta
``None`` significa "No sé" y nunca equivale a "No".

Decisiones del equipo que van más allá de la guía:

- Desmayo, confusión o convulsiones se tratan como grupo C.
- Sangrado en la piel (petequias) cuenta como signo de alarma.
- No tolerar líquidos o no orinar lleva a consulta inmediata (B1).
- Los menores de 18 años y las personas de 65 o más no quedan en A.
- Un "No sé" impide quedar en A.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

C, B2, B1, A = "C", "B2", "B1", "A"
PRIORIDAD = (C, B2, B1, A)

PASOS = ("gravedad", "alarma", "condiciones", "liquidos")

#: Paso 1. Un "sí" es dengue grave (grupo C; págs. 15 y 52).
GRAVEDAD = {
    "dificultad_respirar": "¿Te cuesta respirar?",
    "choque": "¿Tienes las manos o los pies pálidos, fríos o húmedos, o te has desmayado?",
    "sangrado_grave": "¿Has vomitado sangre, tienes heces negras o un sangrado abundante?",
    "conciencia": "¿Has tenido confusión o convulsiones, o cuesta despertarte?",
}
#: Paso 2. Un "sí" es dengue con signos de alarma (grupo B2; págs. 38, 51 y 112).
ALARMA = {
    "dolor_abdominal": "¿Tienes dolor de barriga intenso y continuo, o te duele al tocarla?",
    "vomito_persistente": "¿Has vomitado 3 o más veces en 1 hora, o 4 o más en 6 horas?",
    "sangrado_mucosas": (
        "¿Te sangran las encías o la nariz, tienes sangrado vaginal fuera de lo normal, sangre "
        "en la orina o puntos rojos en la piel?"
    ),
    "somnolencia": "¿Estás con mucho sueño, decaimiento o irritabilidad que no es normal?",
    "mareo": "¿Te mareas o sientes que te vas a desmayar al ponerte de pie?",
}
#: Solo se sabe con un examen: es una casilla, no una pregunta obligatoria.
HALLAZGO_MEDICO = (
    "hallazgo_medico",
    "Un médico me dijo que tengo líquido acumulado, el hígado grande o el hematocrito subiendo",
)
#: Paso 3. Afecciones asociadas y riesgo social (grupo B1; págs. 37 y 50).
CONDICIONES = {
    "embarazo": "Embarazo",
    "obesidad": "Obesidad",
    "hipertension": "Hipertensión (presión alta)",
    "diabetes": "Diabetes",
    "asma": "Asma u otra enfermedad pulmonar",
    "renal": "Enfermedad de los riñones",
    "sangre": "Enfermedad de la sangre (por ejemplo, anemia hemolítica)",
    "higado": "Enfermedad crónica del hígado",
    "ulcera": "Úlcera o gastritis",
    "anticoagulantes": "Tomo anticoagulantes",
    "otra": "Otra enfermedad crónica",
}
SOCIALES = {
    "vive_solo": "Vivo solo o sola",
    "vive_lejos": "Vivo lejos de donde puedo recibir atención médica",
    "sin_transporte": "No tengo cómo transportarme",
    "pobreza": "Vivo en pobreza extrema",
}
#: Paso 4. Requisitos para manejar en casa (grupo A; págs. 35 y 49). Aquí el "no" es lo malo.
HIDRATACION = {
    "tolera_liquidos": "¿Puedes tomar líquidos y retenerlos sin problema?",
    "orino": "¿Has orinado por lo menos una vez en las últimas 6 horas?",
}


@dataclass(frozen=True)
class Resultado:
    grupo: str
    motivos: tuple[str, ...]


@dataclass(frozen=True)
class Guia:
    nombre: str
    titulo: str
    hacer: tuple[str, ...]
    evitar: tuple[str, ...]
    volver: tuple[str, ...]
    paginas: str


def decidir(datos: Mapping[str, object]) -> Resultado | str:
    """Recorre el árbol: devuelve el grupo o el nombre del paso que falta responder."""
    graves = tuple(texto for clave, texto in GRAVEDAD.items() if datos.get(clave) is True)
    if graves:
        return Resultado(C, graves)
    if any(clave not in datos for clave in GRAVEDAD):
        return "gravedad"

    alarmas = tuple(
        texto for clave, texto in (*ALARMA.items(), HALLAZGO_MEDICO) if datos.get(clave) is True
    )
    if alarmas:
        return Resultado(B2, alarmas)
    if any(clave not in datos for clave in ALARMA):
        return "alarma"

    if datos.get("edad") is None or "factores" not in datos:
        return "condiciones"
    edad, factores = datos["edad"], datos["factores"]
    motivos = []
    if edad < 1:
        motivos.append("Menor de 1 año")
    elif edad < 18:
        motivos.append("Menor de 18 años")
    elif edad >= 65:
        motivos.append("65 años o más")
    motivos += [texto for clave, texto in (CONDICIONES | SOCIALES).items() if clave in factores]
    if motivos:
        return Resultado(B1, tuple(motivos))

    if any(clave not in datos for clave in HIDRATACION):
        return "liquidos"
    if datos["tolera_liquidos"] is not True:
        motivos.append("No confirmas que toleres los líquidos")
    if datos["orino"] is not True:
        motivos.append("No confirmas haber orinado en las últimas 6 horas")
    motivos += [
        f"Respondiste «No sé» a: {texto}"
        for clave, texto in (GRAVEDAD | ALARMA).items()
        if datos[clave] is None
    ]
    if motivos:
        return Resultado(B1, tuple(motivos))
    return Resultado(A, ("Sin signos de alarma, sin afecciones asociadas ni riesgo social",))


#: Recomendaciones redactadas a partir de la guía. Los líquidos por vena no se muestran: los
#: decide y administra el personal de salud.
GUIAS = {
    C: Guia(
        nombre="Dengue grave",
        titulo="Es una emergencia: ve a urgencias ya o llama al 123",
        hacer=(
            "Sal ahora hacia un hospital; no esperes a ver si mejora.",
            "Pide que alguien te acompañe y te lleve: no conduzcas.",
            "Di al llegar que tienes dengue y qué síntomas de gravedad presentas.",
        ),
        evitar=(
            "No tomes aspirina, ibuprofeno, diclofenaco ni otros antiinflamatorios.",
            "No te apliques inyecciones.",
            "No te quedes en casa tomando líquidos como único tratamiento.",
        ),
        volver=(),
        paginas="15, 36, 39-40 y 52",
    ),
    B2: Guia(
        nombre="Dengue con signos de alarma",
        titulo="Ve hoy mismo, sin demora, a un hospital",
        hacer=(
            "Necesitas que te hidraten y te vigilen en un servicio de salud.",
            "Ten a mano desde cuándo tienes fiebre, cuánto líquido has tomado y a qué hora "
            "orinaste por última vez.",
            "El control sigue hasta 48 horas después de que desaparezca la fiebre.",
        ),
        evitar=(
            "No esperes en casa a que baje la fiebre: ahí empieza la fase crítica.",
            "No tomes aspirina, ibuprofeno, diclofenaco ni otros antiinflamatorios.",
            "No te apliques inyecciones.",
        ),
        volver=(
            "Si te cuesta respirar, te desmayas, te confundes o sangras mucho, es una "
            "emergencia: llama al 123.",
        ),
        paginas="37-39 y 51",
    ),
    B1: Guia(
        nombre="Dengue sin signos de alarma, con condición asociada o riesgo",
        titulo="Consulta hoy para quedar en observación",
        hacer=(
            "Ve a un servicio de salud: la guía indica vigilancia por personal de salud "
            "mientras dure la fiebre y hasta 48 horas después.",
            "Pide un hemograma y cuenta tus enfermedades y los medicamentos que tomas.",
            "Sigue tomando líquidos y usa mosquitero mientras tengas fiebre.",
        ),
        evitar=(
            "No tomes aspirina, ibuprofeno, diclofenaco ni otros antiinflamatorios.",
            "No te automediques ni uses antibióticos o corticoides por tu cuenta.",
            "No te apliques inyecciones.",
            "No suspendas tus medicamentos habituales sin consultarlo.",
        ),
        volver=(
            "Dolor de barriga, vómitos o cualquier sangrado.",
            "Mucho sueño, confusión, desmayo o convulsiones.",
            "Manos o pies fríos y pálidos, o dificultad para respirar.",
            "No orinar en 6 horas.",
        ),
        paginas="37 y 50",
    ),
    A: Guia(
        nombre="Dengue sin signos de alarma",
        titulo="Puedes cuidarte en casa, con control médico",
        hacer=(
            "Reposo en cama y mosquitero mientras tengas fiebre, sobre todo de día.",
            "Comida normal y muchos líquidos: al menos 5 vasos de 250 ml al día.",
            "Para la fiebre o el dolor, solo paracetamol: 500 mg cada 6 horas, máximo 4 g al día.",
            "Puedes ponerte paños de agua tibia en la frente.",
            "Control médico cada 48 horas con hemograma, hasta 24 a 48 horas después de que baje "
            "la fiebre sin tomar medicamentos para bajarla.",
            "Ten una persona adulta que te acompañe y elimina los criaderos de mosquitos.",
        ),
        evitar=(
            "No tomes aspirina, ibuprofeno, diclofenaco ni otros antiinflamatorios.",
            "No uses antibióticos, corticoides ni anticoagulantes por tu cuenta.",
            "No te apliques inyecciones ni uses supositorios.",
        ),
        volver=(
            "Cualquier sangrado o puntos rojos en la piel.",
            "Dolor de barriga o vómitos.",
            "Mucho sueño, confusión, desmayo o convulsiones.",
            "Manos o pies pálidos, fríos o húmedos, o dificultad para respirar.",
            "No orinar en 6 horas, o sentirte peor.",
        ),
        paginas="35-36 y 49",
    ),
}

#: Para mostrar el árbol en la página (formato DOT).
ARBOL = """
digraph {
  bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#F3EBD6", color="#075E59",
        fontcolor="#0F3431", fontname="sans-serif"];
  edge [color="#4D6663", fontcolor="#0F3431", fontname="sans-serif"];
  q1 [label="¿Signos de gravedad?"];
  q2 [label="¿Signos de alarma?"];
  q3 [label="¿Condición asociada,\\nedad o riesgo social?"];
  q4 [label="¿Tolera líquidos y ha orinado,\\ny no hay respuestas «No sé»?"];
  c [label="C · Urgencias ya", fillcolor="#CD3939", fontcolor="white"];
  b2 [label="B2 · Hospital hoy", fillcolor="#F0A58A"];
  b1 [label="B1 · Consulta hoy", fillcolor="#F4C64F"];
  a [label="A · Casa con control", fillcolor="#B8D6CA"];
  q1 -> c [label="Sí"]; q1 -> q2 [label="No"];
  q2 -> b2 [label="Sí"]; q2 -> q3 [label="No"];
  q3 -> b1 [label="Sí"]; q3 -> q4 [label="No"];
  q4 -> b1 [label="No"]; q4 -> a [label="Sí"];
}
"""
