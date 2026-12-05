# Brote de dengue por departamento (misma fuente y regla que por municipio)

Generado por `python -m dengue_ruta.models.departamento`.

- Fuente: SIVIGILA: datos.gov.co (2007-2024) y microdatos del Portal Sivigila (2025). Departamento = suma de sus municipios; los distritos cuentan dentro de su departamento y Bogotá D.C. va aparte.
- Modelo: **bosque**, el elegido por el protocolo municipal. Entrenado 2012-2022, probado 2023-2024.
- 32 territorios; brote en 42% de la prueba.

## Regla de brote (la misma en los dos niveles)

- Se suman dengue (210) y dengue grave (220).
- Histórico 4hyg-wa9d hasta 2022; wns8-p38i desde 2023. En 2022, que está en los dos, suman los mismos casos (comparación en data/raw/municipios/cruce_2022.json).
- Semana sin registro = 0 casos.
- Se descartan códigos sin municipio en DIVIPOLA (desconocido o exterior).
- 2025 sale de los microdatos del Portal Sivigila: solo dengue (210), sin personas contagiadas en el exterior ni municipios que no aparecían hasta 2024.
- Canal: media geométrica de la misma ventana en los 5 años anteriores; límite = límite superior del IC 95 %. No se excluyen años epidémicos.
- Brote: casos de 4 semanas sobre el límite y al menos 5.
- Solo se evalúan municipios con 20 o más casos en las últimas 52 semanas.
- Sin población ni clima en esta versión.

## Prueba 2023-2024 por departamento

Las reglas simples avisan si su puntaje es positivo; el modelo, desde 50 %.

| modelo | precision_promedio | auc | aciertos_de_los_avisos | brotes_detectados | nuevos_precision_promedio |
| --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.936 | 0.949 | 0.865 | 0.849 | 0.371 |
| cerca_del_limite | 0.947 | 0.96 | 0.87 | 0.869 | 0.539 |
| bosque | 0.96 | 0.968 | 0.924 | 0.829 | 0.59 |

## Prueba extra: 2025 (mismo modelo, año que no se usó para nada)

| modelo | precision_promedio | auc | aciertos_de_los_avisos | brotes_detectados | nuevos_precision_promedio |
| --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.857 | 0.97 | 0.728 | 0.854 | 0.31 |
| cerca_del_limite | 0.885 | 0.979 | 0.763 | 0.843 | 0.246 |
| bosque | 0.88 | 0.981 | 0.848 | 0.818 | 0.329 |

## Departamento frente a municipio (avisos desde 50 %)

| modelo | precision_promedio | auc | aciertos_de_los_avisos | brotes_detectados | nuevos_precision_promedio |
| --- | --- | --- | --- | --- | --- |
| departamento | 0.96 | 0.968 | 0.924 | 0.829 | 0.59 |
| municipio | 0.9 | 0.931 | 0.844 | 0.752 | 0.478 |

## ¿La probabilidad es creíble?

| probabilidad_dada | casos | promedio_dado | brotes_reales |
| --- | --- | --- | --- |
| 0-10 % | 1232 | 0.03 | 0.01 |
| 10-25 % | 367 | 0.17 | 0.17 |
| 25-50 % | 386 | 0.38 | 0.41 |
| 50-75 % | 270 | 0.63 | 0.76 |
| 75-100 % | 945 | 0.9 | 0.97 |

Brier: 0.0737.
