# Modelo A: ¿tiene dengue? (experimental)

Generado por `dengue-ruta clinical`.

- Personas: 4999 ({'brasil': 4638, 'malasia': 361}); 2484 con dengue.
- 3749 de desarrollo y 1250 de prueba.
- Variables: edad, mujer, dias_sintomas, fiebre, dolor_cabeza, dolor_ojos, dolor_muscular, nauseas, vomito, erupcion, diabetes, hipertension.
- Elección: el modelo más simple a menos de 0.01 del mejor AUC de desarrollo.
- Elegido: **logistica** (corte de alta sensibilidad 0.416).

## Desarrollo (validación cruzada)

| modelo | AUC | desviación | exactitud (corte 0.5) |
| --- | --- | --- | --- |
| bayes_ingenuo | 0.57 | 0.013 | 0.555 |
| logistica | 0.582 | 0.011 | 0.561 |
| arbol | 0.563 | 0.016 | 0.551 |
| vecinos_knn | 0.566 | 0.017 | 0.553 |
| bosque | 0.585 | 0.01 | 0.564 |
| boosting | 0.574 | 0.014 | 0.554 |

## Prueba (personas nunca usadas para elegir)

`exactitud`, `sensibilidad` y `especificidad` usan el corte 0.5 (en la regla, 2 criterios).
Las columnas `corte_alto` buscan no dejar pasar casos.

| modelo | auc | ic95_auc | exactitud | sensibilidad | especificidad | sens_corte_alto | espec_corte_alto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bayes_ingenuo | 0.572 | 0.540 a 0.601 | 0.561 | 0.464 | 0.657 | 0.902 | 0.143 |
| logistica | 0.581 | 0.550 a 0.611 | 0.555 | 0.536 | 0.574 | 0.892 | 0.159 |
| arbol | 0.56 | 0.529 a 0.591 | 0.551 | 0.535 | 0.568 | 0.911 | 0.116 |
| vecinos_knn | 0.578 | 0.548 a 0.610 | 0.555 | 0.494 | 0.615 | 0.903 | 0.169 |
| bosque | 0.584 | 0.552 a 0.615 | 0.564 | 0.525 | 0.603 | 0.86 | 0.207 |
| boosting | 0.578 | 0.547 a 0.608 | 0.558 | 0.48 | 0.634 | 0.937 | 0.102 |
| sin_informacion | 0.5 | 0.500 a 0.500 | 0.503 | 0.0 | 1.0 | 1.0 | 0.0 |
| regla_oms_simplificada | 0.518 | 0.490 a 0.546 | 0.517 | 0.494 | 0.539 | 0.966 | 0.035 |

## logistica comparado con los demás (prueba)

| frente a | diferencia de AUC | ic95 |
| --- | --- | --- |
| bayes_ingenuo | 0.009 | -0.005 a 0.025 |
| arbol | 0.021 | -0.003 a 0.045 |
| vecinos_knn | 0.003 | -0.023 a 0.028 |
| bosque | -0.003 | -0.021 a 0.015 |
| boosting | 0.003 | -0.014 a 0.020 |
| regla_oms_simplificada | 0.063 | 0.030 a 0.098 |

## Dónde falla logistica (prueba, corte 0.5)

| grupo | personas | auc | sensibilidad | especificidad |
| --- | --- | --- | --- | --- |
| Brasil | 1160 | 0.589 | 0.529 | 0.598 |
| Malasia | 90 | 0.508 | 0.634 | 0.286 |
| Brasil, solo pruebas PCR | 302 | 0.504 | 0.524 | 0.416 |
| 18 a 39 años | 700 | 0.565 | 0.375 | 0.711 |
| 40 años o más | 550 | 0.567 | 0.711 | 0.369 |
| 0 a 2 días de síntomas | 583 | 0.561 | 0.356 | 0.742 |
| 3 días o más | 667 | 0.572 | 0.667 | 0.397 |
| con fiebre | 1044 | 0.573 | 0.599 | 0.492 |
| sin fiebre | 206 | 0.533 | 0.141 | 0.917 |

## Entrenado solo con Brasil y probado en Malasia

AUC 0.541 (IC 95 %: 0.481 a 0.602).

## Qué variables pesan (cuánto cae el AUC al desordenarlas)

| variable | caida |
| --- | --- |
| edad | 0.0263 |
| fiebre | 0.0217 |
| dias_sintomas | 0.018 |
| erupcion | 0.0109 |
| dolor_cabeza | 0.0052 |
| dolor_ojos | 0.0029 |
| mujer | 0.0009 |
| nauseas | -0.0 |
| hipertension | -0.0006 |
| vomito | -0.0007 |
| dolor_muscular | -0.0015 |
| diabetes | -0.0018 |
