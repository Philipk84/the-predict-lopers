# Plan de trabajo para 3 personas

> Plan inicial del viernes. El proyecto cambió después (ver «Aprendizajes» en el README): el
> tablero de la IPS y los preavisos ya no hacen parte de la página web.

**Cierre: sábado 5 de diciembre, 10:00 a. m.** Presentación de 6 minutos + 4 de preguntas.

Primero **las tres trabajan en datos en paralelo**, cada una con una fuente de punta a punta
(bronce → plata → oro → calidad). Luego cada una entrena o construye sobre lo suyo.

## Fase 1: datos (viernes, hasta las 9 p. m.)

| | Persona 1 · Casos | Persona 2 · Clima | Persona 3 · Clínica |
| --- | --- | --- | --- |
| Fuente | SIVIGILA | ERA5 e IDEAM | Cohorte de adultos (Malasia) |
| Descargar | `dengue-ruta download sivigila` | `dengue-ruta download era5 ideam` | `dengue-ruta download cohort` |
| Ejecutar | `dengue-ruta run casos` | `dengue-ruta run clima` | `dengue-ruta run clinica` |
| Código | `datos/casos.py`, `extract/sivigila.py` | `datos/clima.py`, `extract/era5.py`, `extract/ideam.py` | `datos/clinica.py`, `extract/cohort.py` |
| SQL | `sql/casos/` | `sql/clima/` | `sql/clinica/` |
| Prueba | `tests/test_datos_casos.py` | `tests/test_datos_clima.py` | `tests/test_datos_clinica.py` |
| Oro | `casos_semanales.csv` | `clima_semanal.csv` | `clinica/casos_clinicos.csv` |
| Reporte | `calidad_casos.md` | `calidad_clima.md` | `calidad_clinica.md` |
| Rama | `datos-casos` | `datos-clima` | `datos-clinica` |

Las rutas de código son relativas a `src/dengue_ruta/` y las de oro a `data/gold/`.

### Persona 1 · Casos
- [ ] Revisar picos y cambios bruscos de la serie; anotar qué se decide y por qué.
- [ ] Comparar el total anual con una cifra oficial (boletín del INS).
- [ ] Evaluar si agregar años anteriores a 2022 para entrenar (hoy hay solo 2 de desarrollo).
- [ ] Opcional: microdatos del portal SIVIGILA (descarga manual) para signos de alarma y edad.

### Persona 2 · Clima
- [ ] Elegir estaciones IDEAM comparables (ver la tabla de estaciones del reporte).
- [ ] Comparar IDEAM con ERA5 en las semanas donde ambos existen.
- [ ] Probar rezagos de lluvia y temperatura que se relacionen con los casos.
- [ ] Opcional: humedad (IDEAM `uext-mhny` o ERA5).

### Persona 3 · Clínica
- [ ] Decidir qué hacer con las temperaturas de 36.0 (marcadas como dudosas).
- [ ] Revisar valores fuera de rango y el balance de clases.
- [ ] Alinear las variables con el formulario del paciente (`triage.py`): "vómito" de la
      cohorte no es "vómito persistente".
- [ ] Anotar el límite: pacientes de Malasia, todos con fiebre.

### Reglas para no chocar
- Cada persona edita solo sus archivos.
- Compartidos (`config.py`, `quality.py`, `warehouse.py`, `pipeline.py`, `pyproject.toml`):
  avisar antes de cambiarlos.
- Los nombres de columnas oro son el contrato: ver [diccionario_de_datos.md](diccionario_de_datos.md).
- Cada decisión de limpieza va en la lista `DECISIONES` de su módulo; sale en su reporte.

**Listo cuando:** `dengue-ruta run` y `pytest` pasan en `main` con las tres ramas unidas.

## Fase 2: modelos y web (viernes 9 p. m. en adelante)

| Persona | Trabajo | Archivos | Rúbrica |
| --- | --- | --- | --- |
| 1 | Modelo B: pronóstico semanal (`dengue-ruta forecast`) | `models/forecast.py` | C3 |
| 2 | Tablero IPS, despliegue y README | `app/pages/2_IPS.py`, `store.py` | C5 |
| 3 | Modelo A (`dengue.load_training`) y vista paciente | `models/clinical.py`, `app/pages/1_Paciente.py`, `triage.py` | C3, C5 |

La persona 2 ayuda a la 1 a probar variables de clima en el pronóstico.

## Cronograma

| Hora | Qué pasa |
| --- | --- |
| Vie, ya | Clonar, instalar, crear su rama. Preguntar a los mentores de Loka antes de las 6 p. m. |
| Vie hasta 9 p. m. | Fase 1. Unir las tres ramas al terminar |
| Vie 9 p. m. – 12 a. m. | Fase 2: primeras métricas y primer despliegue |
| 12 – 6 a. m. | Turnos para dormir (mínimo 3 h cada persona) |
| Sáb 6 – 8 a. m. | Cifras finales, comparación de C1, video de respaldo |
| Sáb 8 – 9 a. m. | Diapositivas y dos ensayos cronometrados |
| Sáb 9 – 9:45 a. m. | Congelar código, repositorio público, probar enlaces |

## C1: la comparación cuantitativa (las tres)

El nivel 5 pide demostrar con cifras que funciona mejor que lo actual. Propuesta: la misma
lista de preavisos ficticios sin ordenar frente al tablero; medir el tiempo en encontrar los
prioritarios y cuántos se identifican bien, con 3 a 5 voluntarios. Presentarlo como prueba
simulada. Para el pronóstico, comparar contra repetir el último conteo.

## Flujo de Git

Una rama por persona y por fase, cambios pequeños, unir a `main` con pull request.
Antes de unir: `ruff check .` y `pytest`. Los archivos de `data/gold/` que salen de la unión
se regeneran en `main`, no se editan a mano.

## Pendiente de confirmar con la organización

Regla del bonus de talleres: la diapositiva dice al menos 2 asistentes; la rúbrica, mayoría
del equipo.
