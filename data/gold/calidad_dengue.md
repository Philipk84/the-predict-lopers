# Calidad: `gold.casos_dengue`

Generado por `dengue-ruta run`.

## Filas

| Tabla | Filas |
| --- | ---: |
| `bronze.brasil` (entrada) | 509493 |
| `silver.cohorte_completa` (entrada) | 361 |
| `gold.casos_dengue` (salida) | 4999 |

## Faltantes por campo

| Campo | Vacíos |
| --- | ---: |
| `origen` | 0 |
| `confirmacion` | 0 |
| `dengue` | 0 |
| `edad` | 0 |
| `mujer` | 0 |
| `dias_sintomas` | 0 |
| `fiebre` | 0 |
| `dolor_cabeza` | 0 |
| `dolor_ojos` | 0 |
| `dolor_muscular` | 0 |
| `nauseas` | 0 |
| `vomito` | 0 |
| `erupcion` | 0 |
| `diabetes` | 0 |
| `hipertension` | 0 |

## Origen y tipo de prueba

| origen | confirmacion | dengue | personas |
| --- | --- | --- | --- |
| brasil | ns1_negativa | 0 | 1904 |
| brasil | ns1_positiva | 1 | 1537 |
| brasil | pcr_negativa | 0 | 415 |
| brasil | pcr_positiva | 1 | 782 |
| malasia | cohorte | 0 | 196 |
| malasia | cohorte | 1 | 165 |

## Porcentaje con cada síntoma

| origen | dengue | fiebre | dolor_cabeza | dolor_ojos | dolor_muscular | nauseas | vomito | erupcion | diabetes | hipertension |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| brasil | 0 | 78.8 | 75.4 | 24.1 | 80.9 | 38.9 | 24.5 | 7.4 | 4.2 | 9.1 |
| brasil | 1 | 85.4 | 79.6 | 29.0 | 83.3 | 42.3 | 26.0 | 10.1 | 4.7 | 11.5 |
| malasia | 0 | 100.0 | 87.8 | 51.5 | 92.9 | 68.9 | 38.3 | 7.7 | 10.2 | 11.7 |
| malasia | 1 | 100.0 | 88.5 | 50.3 | 87.9 | 60.0 | 38.2 | 23.0 | 3.0 | 7.3 |

## Chequeos

```text
[OK   ] Tamaño pedido: 4999 de 5000
[OK   ] Sin vacíos: 0 filas con vacíos
[OK   ] Brasil con ambas clases: 2319 positivos y 2319 negativos
[OK   ] Positivos emparejados: faltan 0
```

## Decisiones de limpieza

- Cada fila es una persona; las dos fuentes se apilan, no se cruzan personas.
- Solo adultos y solo variables presentes en ambas fuentes y contestables en una encuesta.
- Se excluyen temperatura, tos, dolor de garganta, diarrea y similares: Brasil no las tiene.
- Dolor abdominal y sangrado se excluyen: Brasil solo los registra en casos con alarma.
- Brasil no trae descartados: negativo = prueba PCR o NS1 negativa en los días 0 a 5.
- NS1 negativa no descarta dengue del todo: algunos negativos pueden ser dengue.
- Positivos de Brasil tomados del mismo estado y mes que los negativos.
- La cohorte de Malasia incluyó solo personas con fiebre: fiebre = 1 para todas.
- origen y confirmacion sirven para evaluar; el modelo no los usa.
