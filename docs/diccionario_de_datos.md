# Diccionario de datos (contrato entre las tres personas)

Todas las rutas son de `data/gold/`. Semanas del calendario INS, de domingo a sábado.

## `casos_semanales.csv` (Persona 1)

| Columna | Descripción |
| --- | --- |
| `cod_municipio` | DIVIPOLA (`76001`) |
| `ano`, `semana` | Semana epidemiológica |
| `fecha_inicio` | Domingo en que empieza |
| `conteo` | Casos notificados, evento 210 |

## `clima_semanal.csv` (Persona 2)

| Columna | Descripción |
| --- | --- |
| `ano`, `semana` | Semana epidemiológica |
| `precipitacion_mm`, `temperatura_media` | ERA5: suma y promedio semanal |
| `dias_clima` | Días ERA5 con ambas variables (0 a 7) |
| `ideam_precipitacion_mm`, `ideam_temperatura_media` | IDEAM; vacío si no hay dato |
| `ideam_dias_precipitacion`, `ideam_dias_temperatura` | Días con dato IDEAM |

## `clinica/casos_clinicos.csv` (Persona 3, no se publica)

| Columna | Descripción |
| --- | --- |
| `id` | Identificador del estudio |
| `dengue` | Etiqueta: 1 confirmado, 0 no |
| `edad`, `sexo`, `dias_sintomas`, `temperatura` | Al momento de consultar |
| Síntomas | 1 sí, 0 no, vacío desconocido. Lista en `datos/clinica.py` (`FEATURES`) |
| `temperatura_dudosa` | 1 si la temperatura es 36.0 exacta |

## `series_semanales.csv` (unión de 1 y 2, entrada del Modelo B)

`cod_municipio`, `ano`, `semana`, `conteo` y las columnas de clima de `clima_semanal.csv`.

## `pronosticos.csv`

`ano`, `semana` (la pronosticada), `observado`, una columna por modelo, `estimado` (modelo
seleccionado), `umbral`, `aviso`.

## SQLite `preavisos_demo`

`codigo` aleatorio, `ips`, `hora_aviso` (hora de Colombia), `franja`, `prioridad`, `motivos`,
`estado` (`enviado`, `recibido`, `llegó`, `no llegó`). Sin nombres, documentos ni direcciones.
