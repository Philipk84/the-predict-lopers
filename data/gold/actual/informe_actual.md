# Brote de dengue por departamento: aviso actual

Generado por `python -m dengue_ruta.models.actual`.

- Datos del boletín hasta 2026-11-21; avisa del 2026-11-22 al 2026-12-19.
- 37 territorios. Elegido con 2022: **bosque**.
- Brote en 63% de la prueba 2023-2024.
- Lo esperado: 5 años que terminan dos años antes (en 2026, 2020-2024; falta 2025), sin el más alto de los cinco.
- La situación actual coincide con la del INS en 32 de 37 territorios. La regla de descartar el año más alto se eligió con esa comparación.
- Las cifras de 2026 son preliminares.

## Desarrollo (2022)

| modelo | precision_promedio | auc | aciertos_de_los_avisos | brotes_detectados | nuevos_precision_promedio |
| --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.888 | 0.937 | 0.814 | 0.803 | 0.318 |
| cerca_del_limite | 0.939 | 0.968 | 0.857 | 0.878 | 0.718 |
| logistica | 0.943 | 0.968 | 0.876 | 0.848 | 0.706 |
| bosque | 0.955 | 0.973 | 0.885 | 0.837 | 0.745 |
| boosting | 0.951 | 0.971 | 0.881 | 0.842 | 0.738 |

## Prueba (2023-2024)

| modelo | precision_promedio | auc | aciertos_de_los_avisos | brotes_detectados | nuevos_precision_promedio |
| --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.953 | 0.933 | 0.898 | 0.893 | 0.403 |
| cerca_del_limite | 0.971 | 0.961 | 0.923 | 0.922 | 0.653 |
| logistica | 0.975 | 0.964 | 0.936 | 0.914 | 0.641 |
| bosque | 0.981 | 0.97 | 0.943 | 0.909 | 0.698 |
| boosting | 0.981 | 0.97 | 0.934 | 0.907 | 0.71 |

## La misma prueba por departamento completo (página Riesgo en mi zona)

| modelo | precision_promedio | auc | aciertos_de_los_avisos | brotes_detectados | nuevos_precision_promedio |
| --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.956 | 0.938 | 0.904 | 0.899 | 0.371 |
| cerca_del_limite | 0.971 | 0.963 | 0.925 | 0.928 | 0.635 |
| logistica | 0.975 | 0.965 | 0.936 | 0.922 | 0.61 |
| bosque | 0.983 | 0.973 | 0.944 | 0.916 | 0.675 |
| boosting | 0.982 | 0.971 | 0.934 | 0.912 | 0.669 |

## Prueba si falta por reportar el 20 % de las últimas 4 semanas

| modelo | precision_promedio | auc | aciertos_de_los_avisos | brotes_detectados | nuevos_precision_promedio |
| --- | --- | --- | --- | --- | --- |
| sigue_en_brote | 0.953 | 0.933 | 0.932 | 0.812 | 0.564 |
| cerca_del_limite | 0.97 | 0.961 | 0.957 | 0.846 | 0.759 |
| logistica | 0.975 | 0.964 | 0.975 | 0.783 | 0.76 |
| bosque | 0.98 | 0.968 | 0.977 | 0.797 | 0.808 |
| boosting | 0.979 | 0.966 | 0.973 | 0.761 | 0.798 |

## ¿La probabilidad es creíble?

| probabilidad_dada | casos | promedio_dado | brotes_reales |
| --- | --- | --- | --- |
| 0-10 % | 809 | 0.03 | 0.02 |
| 10-25 % | 288 | 0.16 | 0.18 |
| 25-50 % | 370 | 0.37 | 0.39 |
| 50-75 % | 407 | 0.63 | 0.77 |
| 75-100 % | 1826 | 0.94 | 0.98 |
