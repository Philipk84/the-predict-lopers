# Modelo B: pronóstico semanal

Generado por `dengue-ruta forecast`.

- Elección: el modelo más simple a menos de 5 % del mejor MAE de 2023.
- Elegido: **persistencia**.
- Umbral de aviso: 229.5 casos.

## Una semana adelante

| modelo | MAE 2023 (elección) | MAE 2024 | vs persistencia % | IC95 diferencia | RMSE | altas detectadas | falsas alertas |
| --- | --- | --- | --- | --- | --- | --- | --- |
| persistencia | 26.8 | 58.3 | -0.0 | 0.0 a 0.0 | 82.6 | 39/40 | 2 |
| media_movil_4 | 35.8 | 93.1 | 59.7 | 11.5 a 61.0 | 121.9 | 40/40 | 2 |
| ridge_cambio | 28.4 | 72.2 | 23.8 | 2.0 a 31.1 | 93.9 | 39/40 | 1 |
| ridge_cambio_clima | 32.5 | 72.5 | 24.3 | -0.6 a 34.7 | 91.8 | 39/40 | 2 |
| poisson_niveles | 29.9 | 68.3 | 17.1 | -3.7 a 30.2 | 91.2 | 39/40 | 1 |
| poisson_niveles_clima | 31.9 | 74.4 | 27.6 | 2.0 a 34.9 | 92.8 | 40/40 | 2 |
| bosque_cambio_clima | 28.8 | 70.7 | 21.3 | 1.0 a 27.6 | 95.0 | 39/40 | 2 |

## Dónde falla cada uno (MAE 2023 por fase)

| fase | semanas | persistencia | media_movil_4 | ridge_cambio | ridge_cambio_clima | poisson_niveles | poisson_niveles_clima | bosque_cambio_clima |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sube más de 10 % | 18 | 43.4 | 49.6 | 38.2 | 43.1 | 34.2 | 41.5 | 38.4 |
| estable | 25 | 12.5 | 30.5 | 18.2 | 24.5 | 24.0 | 23.9 | 18.9 |
| baja más de 10 % | 9 | 33.4 | 22.7 | 37.1 | 33.8 | 38.0 | 35.1 | 37.1 |

## Dónde falla cada uno (MAE 2024 por fase)

| fase | semanas | persistencia | media_movil_4 | ridge_cambio | ridge_cambio_clima | poisson_niveles | poisson_niveles_clima | bosque_cambio_clima |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sube más de 10 % | 9 | 122.3 | 129.2 | 79.4 | 89.6 | 74.0 | 88.5 | 90.7 |
| estable | 31 | 26.9 | 62.4 | 53.5 | 53.1 | 53.2 | 60.9 | 47.9 |
| baja más de 10 % | 12 | 91.5 | 145.6 | 115.3 | 109.9 | 102.9 | 98.7 | 114.6 |

## Más semanas de anticipación (MAE en 2024)

| semanas adelante | elegido en 2023 | persistencia | media_movil_4 | ridge_cambio | ridge_cambio_clima | poisson_niveles | poisson_niveles_clima | bosque_cambio_clima |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | persistencia | 58.3 | 93.1 | 72.2 | 72.5 | 68.3 | 74.4 | 70.7 |
| 2 | persistencia | 84.2 | 123.9 | 100.5 | 94.6 | 96.0 | 100.5 | 100.1 |
| 3 | persistencia | 116.7 | 156.5 | 129.9 | 124.4 | 124.7 | 131.1 | 135.7 |
| 4 | persistencia | 144.9 | 188.1 | 167.6 | 173.3 | 166.9 | 173.0 | 177.3 |

## Cinco peores semanas de persistencia

| año | semana | observado | estimado | error |
| --- | --- | --- | --- | --- |
| 2024 | 14 | 1103 | 864 | 239 |
| 2024 | 21 | 1295 | 1083 | 212 |
| 2024 | 26 | 1008 | 1219 | 211 |
| 2024 | 18 | 1134 | 969 | 165 |
| 2024 | 30 | 797 | 949 | 152 |
