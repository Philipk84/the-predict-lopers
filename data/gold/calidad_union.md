# Calidad: `gold.series_semanales`

Generado por `dengue-ruta run`.

## Filas

| Tabla | Filas |
| --- | ---: |
| `bronze.oro_casos` (entrada) | 156 |
| `bronze.oro_clima` (entrada) | 162 |
| `gold.series_semanales` (salida) | 156 |

## Faltantes por campo

| Campo | Vacíos |
| --- | ---: |
| `cod_municipio` | 0 |
| `ano` | 0 |
| `semana` | 0 |
| `conteo` | 0 |
| `precipitacion_mm` | 0 |
| `temperatura_media` | 0 |
| `dias_clima` | 0 |
| `ideam_precipitacion_mm` | 71 |
| `ideam_temperatura_media` | 72 |
| `ideam_dias_precipitacion` | 0 |
| `ideam_dias_temperatura` | 0 |

## Chequeos

```text
[OK   ] Misma cantidad de semanas que casos: 156 semanas
[OK   ] Llave única municipio-año-semana: 0 duplicadas
[OK   ] Clima completo en cada semana: 0 incompletas
```

## Decisiones de limpieza

- Se conservan todas las semanas de casos; el clima se une por año y semana.
