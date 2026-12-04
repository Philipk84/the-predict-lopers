# Calidad: `gold.clima_semanal`

Generado por `dengue-ruta run`.

## Filas

| Tabla | Filas |
| --- | ---: |
| `bronze.era5` (entrada) | 1127 |
| `bronze.ideam` (entrada) | 1872 |
| `gold.clima_semanal` (salida) | 162 |

## Faltantes por campo

| Campo | Vacíos |
| --- | ---: |
| `ano` | 0 |
| `semana` | 0 |
| `precipitacion_mm` | 0 |
| `temperatura_media` | 0 |
| `dias_clima` | 0 |
| `ideam_precipitacion_mm` | 71 |
| `ideam_temperatura_media` | 72 |
| `ideam_dias_precipitacion` | 0 |
| `ideam_dias_temperatura` | 0 |

## Cobertura por año (semanas)

| ano | semanas | era5_completo | con_lluvia_ideam | con_temperatura_ideam |
| --- | --- | --- | --- | --- |
| 2021 | 5 | 4 | 5 | 5 |
| 2022 | 52 | 52 | 43 | 43 |
| 2023 | 52 | 52 | 12 | 11 |
| 2024 | 52 | 52 | 30 | 30 |
| 2025 | 1 | 0 | 1 | 1 |

## Estaciones IDEAM

| variable | codigoestacion | dias | desde | hasta | promedio_diario |
| --- | --- | --- | --- | --- | --- |
| precipitacion | 0026055100 | 355 | 2021-12-01 | 2024-12-31 | 1.91 |
| precipitacion | 0026055120 | 368 | 2021-12-01 | 2024-12-31 | 0.85 |
| precipitacion | 0026085160 | 204 | 2024-06-08 | 2024-12-31 | 2.08 |
| precipitacion | 0026085170 | 61 | 2021-12-01 | 2022-02-22 | 1.53 |
| precipitacion | 2629700151 | 72 | 2024-09-04 | 2024-12-31 | 0.0 |
| temperatura | 0026055100 | 333 | 2021-12-01 | 2024-12-31 | 16.88 |
| temperatura | 0026055120 | 275 | 2022-06-01 | 2024-12-31 | 27.38 |
| temperatura | 0026085160 | 204 | 2024-06-08 | 2024-12-31 | 23.31 |

## Chequeos

```text
[OK   ] Llave única año-semana: 0 duplicadas
[OK   ] Siete días de clima ERA5: 0 incompletas
[AVISO] Cobertura IDEAM: 71 semanas sin lluvia
[OK   ] Lecturas IDEAM dudosas: 0 estación-día
```

## Decisiones de limpieza

- Semanas epidemiológicas de domingo a sábado.
- Lluvia: suma semanal en mm. Temperatura: promedio semanal en °C.
- ERA5 es el clima del modelo; IDEAM queda como complemento por sus huecos.
- IDEAM: lluvia fuera de 0-300 mm o temperatura fuera de 5-45 °C se marca y no se promedia.
