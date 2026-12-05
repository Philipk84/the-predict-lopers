# Brote de dengue por municipio, próximas 4 semanas

Generado por `python -m dengue_ruta.models.brote`.

- Elegido con 2022: **bosque**.
- Prueba 2023-2024: 49149 filas, 729 municipios, brote en 38%.

## Datos y decisiones

- Se suman dengue (210) y dengue grave (220).
- Histórico 4hyg-wa9d hasta 2022; wns8-p38i desde 2023. En 2022, que está en los dos, suman los mismos casos (comparación en data/raw/municipios/cruce_2022.json).
- Semana sin registro = 0 casos.
- Se descartan códigos sin municipio en DIVIPOLA (desconocido o exterior).
- 2025 sale de los microdatos del Portal Sivigila: solo dengue (210), sin personas contagiadas en el exterior ni municipios que no aparecían hasta 2024.
- Canal: media geométrica de la misma ventana en los 5 años anteriores; límite = límite superior del IC 95 %. No se excluyen años epidémicos.
- Brote: casos de 4 semanas sobre el límite y al menos 5.
- Solo se evalúan municipios con 20 o más casos en las últimas 52 semanas.
- Sin población ni clima en esta versión.

| chequeo | valor |
| --- | --- |
| filas_entrada | 288450 |
| casos_entrada | 1754144 |
| casos_sin_municipio | 11413 |
| casos_semana_invalida | 0 |
| duplicados | 0 |
| municipios | 1078 |
| semanas | 992 |
| casos_salida | 1742731 |
| casos_municipios_nuevos | 2 |

## Desarrollo (2022)

| modelo | precision_promedio | auc | aciertos_top50 | aciertos_avisos | brotes_detectados | nuevos_precision_promedio | nuevos_aciertos_top50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.659 | 0.881 | 0.642 | 0.623 | 0.646 | 0.219 | 0.234 |
| cerca_del_limite | 0.684 | 0.901 | 0.683 | 0.659 | 0.684 | 0.307 | 0.27 |
| logistica | 0.745 | 0.908 | 0.727 | 0.683 | 0.709 | 0.349 | 0.267 |
| bosque | 0.802 | 0.928 | 0.752 | 0.706 | 0.733 | 0.43 | 0.299 |
| boosting | 0.806 | 0.929 | 0.751 | 0.703 | 0.729 | 0.444 | 0.299 |

## Prueba (2023-2024)

`aciertos_top50`: de los 50 municipios marcados cada semana, fracción que tuvo brote. `aciertos_avisos` y `brotes_detectados` usan tantos avisos como la regla `sigue_en_brote`. `nuevos_*`: solo municipios que no estaban en brote.

| modelo | precision_promedio | auc | aciertos_top50 | aciertos_avisos | brotes_detectados | nuevos_precision_promedio | nuevos_aciertos_top50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.8 | 0.874 | 0.864 | 0.726 | 0.758 | 0.238 | 0.27 |
| cerca_del_limite | 0.815 | 0.891 | 0.863 | 0.749 | 0.781 | 0.297 | 0.345 |
| logistica | 0.86 | 0.909 | 0.917 | 0.77 | 0.803 | 0.355 | 0.372 |
| bosque | 0.9 | 0.931 | 0.963 | 0.788 | 0.821 | 0.479 | 0.422 |
| boosting | 0.903 | 0.932 | 0.964 | 0.79 | 0.824 | 0.486 | 0.43 |

## Prueba extra: 2025 (mismo modelo, año que no se usó para nada)

Brote en 15% de las filas.

| modelo | precision_promedio | auc | aciertos_top50 | aciertos_avisos | brotes_detectados | nuevos_precision_promedio | nuevos_aciertos_top50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.595 | 0.893 | 0.631 | 0.56 | 0.63 | 0.138 | 0.142 |
| cerca_del_limite | 0.64 | 0.914 | 0.666 | 0.599 | 0.674 | 0.201 | 0.221 |
| logistica | 0.726 | 0.926 | 0.742 | 0.63 | 0.71 | 0.255 | 0.251 |
| bosque | 0.788 | 0.944 | 0.79 | 0.657 | 0.74 | 0.389 | 0.311 |
| boosting | 0.79 | 0.945 | 0.794 | 0.662 | 0.745 | 0.393 | 0.319 |

## Prueba 2023

| modelo | precision_promedio | auc | aciertos_top50 | aciertos_avisos | brotes_detectados | nuevos_precision_promedio | nuevos_aciertos_top50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.754 | 0.874 | 0.803 | 0.711 | 0.706 | 0.26 | 0.289 |
| cerca_del_limite | 0.774 | 0.893 | 0.815 | 0.734 | 0.729 | 0.332 | 0.353 |
| logistica | 0.818 | 0.903 | 0.876 | 0.756 | 0.75 | 0.37 | 0.353 |
| bosque | 0.869 | 0.924 | 0.934 | 0.777 | 0.772 | 0.48 | 0.4 |
| boosting | 0.869 | 0.924 | 0.938 | 0.776 | 0.771 | 0.478 | 0.405 |

## Prueba 2024

| modelo | precision_promedio | auc | aciertos_top50 | aciertos_avisos | brotes_detectados | nuevos_precision_promedio | nuevos_aciertos_top50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.824 | 0.874 | 0.93 | 0.734 | 0.786 | 0.226 | 0.25 |
| cerca_del_limite | 0.836 | 0.89 | 0.916 | 0.757 | 0.81 | 0.278 | 0.337 |
| logistica | 0.883 | 0.914 | 0.961 | 0.778 | 0.833 | 0.353 | 0.393 |
| bosque | 0.917 | 0.934 | 0.994 | 0.793 | 0.849 | 0.481 | 0.447 |
| boosting | 0.919 | 0.936 | 0.993 | 0.797 | 0.853 | 0.495 | 0.457 |

## Diferencia de precisión promedio del elegido (IC 95 %)

- Frente a sigue_en_brote: {'todos': [0.079, 0.128], 'nuevos': [0.211, 0.264]}
- Frente a cerca_del_limite: {'todos': [0.065, 0.113], 'nuevos': [0.148, 0.206]}

## ¿La probabilidad es creíble?

| probabilidad_dada | casos | promedio_dado | brotes_reales |
| --- | --- | --- | --- |
| 0-10 % | 17325 | 0.03 | 0.02 |
| 10-25 % | 8028 | 0.17 | 0.17 |
| 25-50 % | 7294 | 0.36 | 0.39 |
| 50-75 % | 5958 | 0.63 | 0.67 |
| 75-100 % | 10544 | 0.91 | 0.95 |

Brier (menos es mejor): {'modelo': 0.1025, 'frecuencia_historica': 0.2673}.
