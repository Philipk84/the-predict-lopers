# Qué modelo usamos y por qué

## Alerta de brotes por municipio (principal)

Cifras de `python -m dengue_ruta.models.brote`; tabla completa en
[informe_brote.md](../data/gold/brote/informe_brote.md).

**Pregunta.** ¿Los casos de las próximas 4 semanas superarán lo esperado en este municipio?

**Cómo se comparó.** Entrenamiento 2012-2021, elección con 2022, prueba con 2023-2024
(reentrenando con 2012-2022). Regla fijada antes de la prueba: el modelo más simple a menos de
0,01 de la mejor precisión promedio.

| Alternativa | Precisión promedio | De 50 marcados, con brote | Brotes nuevos (de 50) | Dónde falla |
| --- | ---: | ---: | ---: | --- |
| Sigue en brote | 0,80 | 43 | 14 | No puede anticipar un brote que aún no empezó |
| Cerca del límite | 0,82 | 43 | 17 | Solo mira al propio municipio y su semana actual: ni tendencia ni vecinos |
| Regresión logística | 0,86 | 46 | 19 | Suma efectos uno a uno: no capta combinaciones (casos subiendo con vecinos en brote) |
| **Bosque aleatorio** | **0,90** | **48** | **21** | En brotes nuevos, 29 de 50 avisos no se cumplen; en departamentos avisa algo menos brotes que la regla simple |
| Boosting | 0,90 | 48 | 22 | Empata con el bosque pero es más complejo de ajustar y explicar; la regla elige el más simple |

- La diferencia del bosque frente a las dos reglas simples tiene un intervalo del 95 % por
  encima de cero.
- Cuando dice 75 % o más, hubo brote 95 % de las veces; cuando dice menos de 10 %, 2 %.
- Comprobaciones aparte (no las genera el comando): con casos dos semanas atrasados la precisión
  promedio es 0,86 frente a 0,77; en brotes sin señal en las 5 semanas previas, 0,45 frente a
  0,26.

**Frente a lo que hay hoy.** El boletín informa qué territorios **ya están** por encima de lo
esperado. La regla "sigue en brote" imita usar ese dato como aviso (con nuestra definición, no
con la del INS): 43 de 50 y 14 de 50 en brotes nuevos, frente a 48 y 21 del modelo. En
precisión promedio, las dos reglas del canal logran 0,66 y 0,68 en 2022 (0,80 y 0,82 en la
prueba) frente a 0,80 del modelo (0,90); en municipios que aún no están en brote, 0,22 y 0,31
(0,24 y 0,30) frente a 0,43 (0,48).

## Alerta por departamento (suma de municipios)

Cifras de `python -m dengue_ruta.models.departamento`; tabla completa en
[informe_departamento.md](../data/gold/departamento/informe_departamento.md).

- **Misma fuente y misma regla que por municipio.** Los casos de cada departamento son la suma de
  los de sus municipios; los distritos cuentan dentro de su departamento y Bogotá D.C. va aparte.
  El canal endémico, la regla de brote y las variables son las de `datos/municipios.py`.
- **Mismo modelo.** Se usa el tipo que eligió el protocolo municipal (bosque aleatorio), sin
  volver a elegir. Entrenado con 2012-2022 y probado con 2023-2024.
- Prueba 2023-2024, 32 territorios, brote en 42 % de las filas. Un aviso es probabilidad de 50 % o
  más; las reglas simples avisan si ya superan su referencia.

| Alternativa | Precisión promedio | AUC | Avisos cumplidos | Brotes avisados |
| --- | ---: | ---: | ---: | ---: |
| Sigue en brote | 0,936 | 0,949 | 87 % | 85 % |
| Cerca del límite | 0,947 | 0,960 | 87 % | 87 % |
| **Bosque aleatorio** | **0,960** | **0,968** | **92 %** | **83 %** |

- El bosque acierta más en sus avisos, pero avisa algo menos brotes que la regla «cerca del
  límite». En brotes nuevos la diferencia es mayor (precisión promedio 0,59 frente a 0,54).
- Con la misma vara (aviso desde 50 %), los municipios logran 84 % de avisos cumplidos y 75 % de
  brotes avisados.
- Entre 50 y 75 % se queda corto: hubo brote 76 % de las veces.

### Prueba extra con 2025

El mismo modelo ya entrenado (2012-2022), aplicado a 2025 sin cambiar nada. 2025 fue tranquilo:
brote en 15 % de las filas municipales.

| Municipios, 2025 | Precisión promedio | AUC | Brotes nuevos (precisión promedio) |
| --- | ---: | ---: | ---: |
| Sigue en brote | 0,595 | 0,893 | 0,138 |
| Cerca del límite | 0,640 | 0,914 | 0,201 |
| **Bosque aleatorio** | **0,788** | **0,944** | **0,389** |

| Departamentos, 2025 | Precisión promedio | Avisos cumplidos | Brotes avisados |
| --- | ---: | ---: | ---: |
| Sigue en brote | 0,857 | 73 % | 85 % |
| Cerca del límite | 0,885 | 76 % | 84 % |
| **Bosque aleatorio** | **0,880** | **85 %** | **82 %** |

- Por municipio la ventaja del bosque es clara. Por departamento su precisión promedio empata con
  la regla «cerca del límite»: cumple más avisos y avisa algo menos brotes.
- Con aviso desde 50 %, los municipios cumplieron 78 % de los avisos y avisaron 62 % de los brotes.
- Los datos de 2025 vienen de otra fuente (microdatos, solo dengue 210).

**Boletín INS 2026 (`models/actual.py`).** Antes alimentaba la página por departamento con otra
definición de lo esperado. La app ya no lo muestra; queda como análisis en
[informe_actual.md](../data/gold/actual/informe_actual.md).

### Validación con 2026 (método del boletín)

Estas cifras son del método del boletín (`models/actual.py`, 37 departamentos y distritos), no
del modelo que dibuja los mapas: es la única forma de probar con datos de 2026. Se rehízo el aviso con los boletines 39 y 43 y se comparó con los casos que el boletín 47
informa para esas semanas: 74 predicciones, 26 con brote. El modelo se entrenó con 2013-2024.
Tabla completa y errores: [informe_validacion_2026.md](../data/gold/actual/informe_validacion_2026.md).

| Alternativa | Avisos cumplidos | Brotes detectados | F1 | Exactitud |
| --- | ---: | ---: | ---: | ---: |
| Sigue en brote | 19 de 24 (79 %) | 19 de 26 (73 %) | 0,76 | 84 % |
| **Cerca del límite** | **22 de 26 (85 %)** | **22 de 26 (85 %)** | **0,85** | **89 %** |
| Bosque aleatorio | 21 de 25 (84 %) | 21 de 26 (81 %) | 0,82 | 88 % |

- **En 2026 el modelo no superó a la regla simple «cerca del límite».** La diferencia es de un
  caso, demasiado poco para decir cuál es mejor.
- **Brotes nuevos** (7 en total): el modelo detectó 3 y la regla simple 4; «sigue en brote», ninguno.
- **Bajó frente a la prueba 2023-2024 de ese método** (94 % y 91 %).
- **Las correcciones del INS pesan mucho.** Las semanas 39-42 pasaron de 13.013 a 10.552 casos
  entre el boletín 43 y el 47. Con la primera cifra, los 11 avisos del boletín 39 se cumplieron;
  con la corregida, 7. Las semanas 43-46 todavía pueden cambiar.
- La regla de descartar el año más alto se eligió mirando la semana 46, dentro de estas fechas.
- No se cambió el modelo después de ver estos resultados.

## Experimento: clima y población en la alerta municipal

El mismo bosque aleatorio, con las mismas filas, agregando variables. Regla fijada antes de
correr: adoptar solo si con 2022 la precisión promedio mejora al menos 0,01. Detalle en
[informe_experimento.md](../data/gold/experimento/informe_experimento.md).

| Versión | Precisión promedio 2022 | Precisión promedio 2023-2024 | Brotes nuevos 2023-2024 |
| --- | ---: | ---: | ---: |
| Actual (21 variables) | 0,802 | 0,900 | 0,479 |
| Con clima | 0,803 | 0,900 | 0,475 |
| Con población | 0,803 | 0,901 | 0,481 |
| Con ambos | 0,803 | 0,900 | 0,479 |

- **Ninguna se adopta:** la mejora máxima fue de 0,001.
- **Clima:** lluvia y temperatura de las 12 semanas anteriores (NASA POWER). **Población:**
  habitantes y casos por 100.000 (DANE).
- **Límites:** celdas de unos 55 x 70 km, que mezclan alturas distintas; solo se probó el
  bosque y el horizonte de 4 semanas. No demuestra que el clima no influya en el dengue.

## Preguntas probables sobre la alerta

**¿Por qué no hay datos de hoy?** El modelo usa los casos de SIVIGILA por municipio y semana, y
necesita los 5 años anteriores de cada lugar. Lo publicado que encontramos llega a 2024 en
datos.gov.co y a 2025 en los microdatos del Portal Sivigila; no hay 2026. El Boletín
Epidemiológico sí trae 2026, pero en un PDF con cifras preliminares, por departamento en periodos
de 4 semanas y solo algunos municipios: no alcanza para este modelo.

**¿Funcionaría con datos de hoy?** Se probó en 2025 sin haber usado ese año. Con los casos
semanales de 2026 el mismo código daría el aviso, pero eso no se ha probado y habría que contar
con el retraso de los reportes.

**¿Por qué no usan clima ni población?** Los probamos y no mejoraron (ver arriba). En el
pronóstico de Cali el clima tampoco ayudó.

**¿Un municipio gris está a salvo?** No. Tiene menos de 20 casos en el último año y no se evalúa.

**¿Evita casos?** No lo hemos medido. Medimos cuántos brotes se anticipan.

# Vistas Paciente e IPS

## Gravedad del dengue: árbol de decisión

Para quien ya tiene dengue. No es un modelo entrenado: son las categorías de la guía de la OPS
(2016), preguntadas en orden. Se detiene en la primera que se cumpla.

| Orden | Pregunta | Resultado si aplica | Páginas |
| --- | --- | --- | --- |
| 1 | Signos de gravedad | C: urgencias ya | 15, 52 |
| 2 | Signos de alarma | B2: hospital hoy | 38, 51, 112 |
| 3 | Afección asociada, edad o riesgo social | B1: consulta hoy | 37, 50 |
| 4 | Tolera líquidos y ha orinado | Si no: B1. Si sí: A, casa con control | 35, 49 |

**Por qué reglas y no aprendizaje automático:** la guía ya define los criterios, no tenemos
pacientes etiquetados por grupo y cada resultado se puede explicar.

**Decisiones del equipo más allá de la guía** (para revisar con un clínico): desmayo, confusión
o convulsiones cuentan como C; las petequias, como signo de alarma; no tolerar líquidos o no
orinar lleva a consulta; menores de 18 y personas de 65 o más no quedan en A; un «No sé» impide
quedar en A; para el paracetamol se muestra la pauta de 500 mg cada 6 horas (la guía trae
también 500 a 750 mg cada 4 a 6 horas) y el control cada 48 horas (en otra parte dice diario).

**Lo que no puede evaluar:** líquido acumulado, hígado grande y hematocrito necesitan examen;
solo se preguntan si un médico ya lo dijo.

Las cifras salen de `dengue-ruta forecast` y `dengue-ruta clinical`, salvo donde se indica. Tablas completas:
[informe_pronostico.md](../data/gold/informe_pronostico.md) e
[informe_clinico.md](../data/gold/informe_clinico.md).

## Resumen

| | Modelo B: casos de la próxima semana | Modelo A: ¿tiene dengue? |
| --- | --- | --- |
| Datos | SIVIGILA y clima de Cali | 4.999 adultos de Brasil y Malasia |
| Referencia simple | Repetir el conteo de esta semana | Regla de 2 criterios (inspirada en OMS 2009) |
| Mejor opción | **La propia referencia simple** | Regresión logística |
| ¿Se usa en la página web? | No (el tablero de la IPS quedó fuera del alcance) | **No**: acierta poco más que el azar |

## Modelo B: pronóstico semanal

**Cómo se comparó.** Cada semana se entrena solo con lo ya observado y se pronostica la
siguiente. Se elige con 2023 y se prueba con 2024. Regla fijada de antemano: el modelo más
simple a menos de 5 % del mejor error de 2023.

| Alternativa | Error 2023 | Error 2024 |
| --- | ---: | ---: |
| **Repetir esta semana** | **26,8** | **58,3** |
| Promedio de 4 semanas | 35,8 | 93,1 |
| Ridge (predice el cambio) | 28,4 | 72,2 |
| Ridge + clima | 32,5 | 72,5 |
| Poisson | 29,9 | 68,3 |
| Poisson + clima | 31,9 | 74,4 |
| Bosque aleatorio + clima | 28,8 | 70,7 |

Error = casos de diferencia por semana, en promedio (MAE). Menos es mejor.

**Por qué repetir esta semana**

1. Tiene el menor error en 2023 (con el que se elige) y en 2024.
2. La ventaja se mantiene a 2, 3 y 4 semanas de anticipación.
3. En 2024, tres de los cinco modelos entrenados son peores según el intervalo del 95 %. En
   Ridge + clima y Poisson sin clima la diferencia no es concluyente, aunque su error es mayor.
4. Con unas 100 semanas para entrenar y una epidemia en 2024 mucho mayor que lo visto antes,
   los modelos tienen poco de dónde aprender.

**Dónde falla.** Llega una semana tarde a los cambios. En las semanas de 2024 en que los casos
subieron más de 10 %, su error fue 122, contra 74 de Poisson. En 2023 se ve lo mismo (43 contra
34). En semanas estables ocurre lo contrario (27 contra 53 en 2024). Esta división usa lo que
pasó después, así que sirve para entender los errores, no para cambiar de modelo cada semana.

**Qué aporta el clima.** Con estos datos, nada medible: agregarlo no mejora de forma consistente
ni a Ridge ni a Poisson. A 2 y 3 semanas, Ridge mejora algo con clima en 2024, pero sigue
por debajo de repetir el conteo.

**Sobre el aviso.** El umbral (229,5 casos) sale de 2022-2023. En 2024, 40 de 52 semanas lo
superan, así que detectar "semanas altas" es fácil y **no** es una buena prueba del modelo.

## Modelo A: ¿tiene dengue?

Solo usa lo que se puede contestar en una encuesta en línea: edad, sexo, días de síntomas,
fiebre, dolor de cabeza, dolor detrás de los ojos, dolor muscular o articular, náuseas,
vómito, erupción, diabetes e hipertensión. Sin temperatura ni exámenes de sangre.

**El dataset.** Se apilan dos fuentes con las variables que ambas tienen: 361 adultos de la
cohorte de Malasia y 4.638 de las notificaciones de Brasil (SINAN 2026). El archivo de Brasil
no trae casos descartados, así que un negativo es quien tuvo PCR o NS1 negativa en los
primeros 5 días. Cada positivo de Brasil sale del mismo estado y mes que un negativo.
Detalle: [calidad_dengue.md](../data/gold/calidad_dengue.md).

**Cómo se comparó.** 3.749 personas para desarrollar y 1.250 apartadas para la prueba. Se
elige por AUC en validación cruzada (0,5 es adivinar; 1 es perfecto): el modelo más simple a
menos de 0,01 del mejor.

| Alternativa | AUC desarrollo | AUC prueba | Exactitud prueba |
| --- | ---: | ---: | ---: |
| Regla de 2 criterios | | 0,52 | 52 % |
| Árbol de decisión | 0,56 | 0,56 | 55 % |
| Vecinos más cercanos (KNN) | 0,57 | 0,58 | 56 % |
| Bayes ingenuo | 0,57 | 0,57 | 56 % |
| Boosting | 0,57 | 0,58 | 56 % |
| **Regresión logística** | **0,58** | **0,58** (IC 95 %: 0,55 a 0,61) | 56 % |
| Bosque aleatorio | 0,59 | 0,58 | 56 % |

**Por qué la logística.** Empata con el bosque (diferencia 0,003, no concluyente), es más
simple y se puede explicar. Sí supera a la regla simple (0,06 de AUC; IC 95 %: 0,03 a 0,10).
Lo que más pesa: edad, fiebre, días de síntomas y erupción.

**Dónde falla.**

- Con corte 0,5 detecta 54 % de los casos y descarta 57 % de los que no son.
- Si se ajusta para detectar 9 de cada 10, solo descarta 16 de cada 100.
- Sin fiebre casi no detecta dengue (14 %).
- En los negativos más confiables (solo PCR) el AUC es 0,50: no distingue.
- Entrenada solo con Brasil y probada en Malasia: AUC 0,54 (IC 95 %: 0,48 a 0,60).

**¿Es por falta de datos o de variables?** Comprobación aparte (no la genera el comando), con
validación cruzada sobre Brasil: con 12.378 personas el AUC queda en 0,60, y al añadir los
demás síntomas y antecedentes de Brasil, en 0,61. El límite está en que los síntomas que
alguien puede contar se parecen mucho entre el dengue y otras enfermedades con fiebre.

**Por qué no se usa en la página web.** Un resultado "no parece dengue" sería poco fiable y podría
retrasar la consulta. La orientación sigue dependiendo de las reglas de señales de alarma.

## Preguntas probables del jurado

**¿Dónde está la IA si gana lo simple?** Probamos cinco modelos en pronóstico y seis en la parte
clínica con la misma prueba. Elegir la opción simple es el resultado de esa comparación.

**¿Entonces para qué sirve el sistema?** Esta sección describe la primera versión. El preaviso a
la IPS y su tablero quedaron fuera del alcance: el equipo decidió no abrir más soluciones.

**¿Miraron 2024 antes de elegir?** La elección usa solo 2023. Ya habíamos visto resultados de
2024 de tres alternativas antes de diseñar esta comparación; lo declaramos.

**¿Por qué cambiaron las cifras de Poisson respecto a la primera versión?** Antes se entrenaba
una sola vez con 2022-2023 (error 135). Ahora se reentrena cada semana, como se usaría de verdad
(error 68).

**¿Qué haría falta para mejorar?** Más años de casos y datos del retraso en la notificación.
Para la parte clínica, no más filas sino mejor información: pacientes de Cali con descarte
confirmado, y alguna medición (por ejemplo hemograma o prueba rápida).

**¿Por qué no dicen que acierta más?** Todas las personas de los datos ya eran sospechosas de
dengue o tenían fiebre. El modelo separa dengue de otras causas, no enfermos de sanos.

## Límites

- Pronóstico: una sola ciudad, tres años y una sola epidemia grande en la prueba.
- SIVIGILA puede corregir conteos después: la evaluación es retrospectiva y optimista.
- Clínica: solo adultos de Brasil y Malasia; no está validada en Cali.
- Muchos negativos vienen de una NS1 negativa, que no descarta dengue del todo.
- La cohorte de Malasia solo incluyó personas con fiebre.
