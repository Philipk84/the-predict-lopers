# Calidad: `gold.casos_clinicos`

Generado por `dengue-ruta run`.

## Filas

| Tabla | Filas |
| --- | ---: |
| `bronze.clinica` (entrada) | 368 |
| `gold.casos_clinicos` (salida) | 361 |

## Faltantes por campo

| Campo | Vacíos |
| --- | ---: |
| `id` | 0 |
| `dengue` | 0 |
| `edad` | 0 |
| `sexo` | 0 |
| `dias_sintomas` | 0 |
| `temperatura` | 0 |
| `dolor_cabeza` | 0 |
| `dolor_ojos` | 0 |
| `dolor_muscular` | 0 |
| `nauseas` | 0 |
| `erupcion` | 0 |
| `vomito` | 0 |
| `dolor_abdominal` | 0 |
| `sangrado` | 0 |
| `dificultad_respirar` | 0 |
| `escalofrios` | 0 |
| `diarrea` | 0 |
| `tos` | 0 |
| `dolor_garganta` | 0 |
| `secrecion_nasal` | 0 |
| `diabetes` | 0 |
| `hipertension` | 0 |
| `temperatura_dudosa` | 0 |

## Ejemplos por clase

| dengue | personas | edad_media |
| --- | --- | --- |
| 0 | 196 | 32.7 |
| 1 | 165 | 32.9 |

## Chequeos

```text
[OK   ] Cohorte con datos: 361 personas
[OK   ] Una fila por persona: 0 repetidas
[OK   ] Hay ambas clases: 2 clases
[AVISO] Filas excluidas: 7 sin etiqueta o menores
[AVISO] Temperaturas dudosas: 71 con 36.0 exacto
```

## Decisiones de limpieza

- Etiqueta: confirmación por laboratorio definida por el estudio.
- Se excluyen pruebas de laboratorio, serotipo, diagnóstico y desenlace (fuga de etiqueta).
- Un valor distinto de sí/no queda vacío: desconocido no equivale a ausente.
- Dolor muscular o articular se une en dolor_muscular.
- Temperatura 36.0 se marca como dudosa porque se repite demasiado.
- Es una cohorte de Malasia: no está validada para pacientes de Cali.
