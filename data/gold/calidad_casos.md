# Calidad: `gold.casos_semanales`

Generado por `dengue-ruta run`.

## Filas

| Tabla | Filas |
| --- | ---: |
| `bronze.sivigila` (entrada) | 156 |
| `gold.casos_semanales` (salida) | 156 |

## Faltantes por campo

| Campo | Vacíos |
| --- | ---: |
| `cod_municipio` | 0 |
| `ano` | 0 |
| `semana` | 0 |
| `fecha_inicio` | 0 |
| `conteo` | 0 |

## Casos por año

| ano | semanas | casos | maximo_semanal |
| --- | --- | --- | --- |
| 2022 | 52 | 2821 | 79 |
| 2023 | 52 | 13125 | 573 |
| 2024 | 52 | 35604 | 1295 |

## Chequeos

```text
[OK   ] Serie con datos: 156 semanas
[OK   ] Conteos no negativos: 0 negativos
[OK   ] Semanas consecutivas: 0 saltos
[OK   ] Filas repetidas en la fuente: 0
```

## Decisiones de limpieza

- Solo evento 210 (dengue) del municipio 76001.
- Los códigos se limpian y completan a cinco dígitos.
- Si hay varias filas de una semana, se suman y se reporta el aviso.
