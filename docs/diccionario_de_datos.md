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

## `clinica/casos_clinicos.csv` (Persona 3)

| Columna | Descripción |
| --- | --- |
| `id` | Identificador del estudio |
| `dengue` | Etiqueta: 1 confirmado, 0 no |
| `edad`, `sexo`, `dias_sintomas`, `temperatura` | Al momento de consultar |
| Síntomas | 1 sí, 0 no, vacío desconocido. Lista en `datos/clinica.py` (`FEATURES`) |
| `temperatura_dudosa` | 1 si la temperatura es 36.0 exacta |

## `clinica/casos_dengue.csv` (entrada del Modelo A)

| Columna | Descripción |
| --- | --- |
| `origen` | `brasil` o `malasia`. No es variable del modelo |
| `confirmacion` | `pcr_positiva`, `ns1_positiva`, `pcr_negativa`, `ns1_negativa` o `cohorte`. No es variable del modelo |
| `dengue` | Etiqueta: 1 sí, 0 no |
| `edad`, `dias_sintomas` | Años cumplidos y días desde el inicio |
| `mujer`, `fiebre`, síntomas, `diabetes`, `hipertension` | 1 sí, 0 no |

## `series_semanales.csv` (unión de 1 y 2, entrada del Modelo B)

`cod_municipio`, `ano`, `semana`, `conteo` y las columnas de clima de `clima_semanal.csv`.

## `pronosticos.csv`

`ano`, `semana` (la pronosticada), `observado`, una columna por alternativa, `estimado` (modelo
seleccionado), `umbral`, `aviso`.

## SQLite `preavisos_demo`

`codigo` aleatorio, `ips`, `hora_aviso` (hora de Colombia), `franja`, `prioridad`, `motivos`,
`estado` (`enviado`, `recibido`, `llegó`, `no llegó`). Sin nombres, documentos ni direcciones.

## `brote/municipio_semana.csv.gz` (alerta por municipio)

| Columna | Descripción |
| --- | --- |
| `cod`, `ano`, `semana` | DIVIPOLA y semana epidemiológica en que se emite el aviso |
| `casos_ultimas_4`, `casos_proximas_4` | Dengue y dengue grave en las 4 semanas hasta la del aviso y en las 4 siguientes |
| `limite` | Lo máximo esperado para las 4 semanas siguientes |
| `en_brote_hoy`, `brote` | 1 si el periodo actual, o el siguiente, supera su límite (mínimo 5 casos) |

## `brote/probabilidades_brote.csv` (página Mapa)

Las columnas anteriores para 2023-2024, más `probabilidad` (0 a 1), `nombre`, `departamento`,
`lat` y `lon`.

## `brote/municipios.geojson`

Contorno simplificado de cada municipio con `cod`, `nombre` y `departamento`.

## `actual/probabilidades_actual.csv` (página Hoy)

| Columna | Descripción |
| --- | --- |
| `entidad` | Departamento o distrito, como lo nombra el boletín |
| `casos_anteriores`, `casos_recientes` | Semanas 39-42 y 43-46 de 2026 |
| `limite` | Lo máximo esperado para las semanas 47-50 |
| `en_brote_hoy` | 1 si las semanas 43-46 superan su límite |
| `probabilidad` | De brote en las semanas 47-50 (0 a 1) |
| `situacion_ins` | `Por encima`, `Alerta` o `Dentro` en la semana 46 (boletín, tabla 14). Solo para comparar |

## `actual/probabilidades_departamento.csv` (página Riesgo en mi zona)

Una fila por departamento y semana de 2023-2024. Los casos de los distritos (Barranquilla,
Cartagena, Santa Marta, Cali y Buenaventura) se suman a su departamento. El modelo se entrena
con 2013-2022.

| Columna | Descripción |
| --- | --- |
| `entidad`, `ano`, `semana` | Departamento y semana del aviso |
| `casos_recientes` | Casos de las 4 semanas hasta la del aviso |
| `limite` | Lo máximo esperado para las 4 semanas siguientes |
| `casos_proximas_4`, `brote` | Lo que pasó después: casos y si superó el límite |
| `probabilidad` | La que dio el modelo (0 a 1) |
