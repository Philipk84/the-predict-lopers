# Experimento: clima y población en la alerta municipal

Generado por `python -m dengue_ruta.models.experimento_clima`.

- Regla: adoptar solo si en 2022 mejora la precisión promedio >= 0.01. Resultado: **actual**.
- Clima: NASA POWER por celda de unos 55 x 70 km. Población: proyecciones del DANE.

## Desarrollo (2022)

| version | precision_promedio | auc | aciertos_top50 | aciertos_avisos | brotes_detectados | nuevos_precision_promedio | nuevos_aciertos_top50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| actual | 0.802 | 0.928 | 0.752 | 0.706 | 0.733 | 0.43 | 0.299 |
| con_clima | 0.803 | 0.928 | 0.753 | 0.707 | 0.733 | 0.431 | 0.297 |
| con_poblacion | 0.803 | 0.928 | 0.755 | 0.707 | 0.734 | 0.428 | 0.3 |
| con_ambos | 0.803 | 0.928 | 0.754 | 0.706 | 0.732 | 0.428 | 0.299 |

## Prueba (2023-2024)

| version | precision_promedio | auc | aciertos_top50 | aciertos_avisos | brotes_detectados | nuevos_precision_promedio | nuevos_aciertos_top50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| actual | 0.9 | 0.931 | 0.963 | 0.788 | 0.821 | 0.479 | 0.422 |
| con_clima | 0.9 | 0.93 | 0.962 | 0.788 | 0.822 | 0.475 | 0.421 |
| con_poblacion | 0.901 | 0.931 | 0.963 | 0.788 | 0.822 | 0.481 | 0.424 |
| con_ambos | 0.9 | 0.93 | 0.964 | 0.788 | 0.822 | 0.479 | 0.422 |

## Diferencia de precisión promedio frente a la actual (IC 95 %, 2023-2024)

| version | todos | brotes_nuevos |
| --- | --- | --- |
| con_clima | [-0.001, -0.0] | [-0.006, -0.001] |
| con_poblacion | [-0.0, 0.001] | [-0.002, 0.006] |
| con_ambos | [-0.001, 0.001] | [-0.002, 0.004] |
