# Arquitectura

## Alerta de brotes

```mermaid
flowchart LR
  H["SIVIGILA por municipio 2007-2025"] --> T["datos/municipios.py: canal, regla y variables"]
  T --> B["models/brote.py"] --> PM["Página Por municipio"]
  T --> D["models/departamento.py: suma de municipios"] --> PD["Página Por departamento"]
  B --> PR["Página Riesgo en mi zona"]
  D --> PR
  G["Contornos geoBoundaries"] --> M["datos/mapa.py y mapa_ligero.py"] --> PM
  M --> PD
  M --> PR
  BO["Boletín INS 47, tabla 13"] -. "solo contraste" .-> A["models/actual.py"]
```

Todo se reconstruye con `dengue-ruta alerta` (con `--descargar` vuelve a bajar las fuentes).

- **Dos niveles, una sola fuente.** Los casos de cada departamento son la suma de los de sus
  municipios (los distritos cuentan dentro de su departamento; Bogotá D.C. va aparte). Así el
  mapa departamental no puede contradecir al municipal por usar otros datos.
- **La misma semana en las tres páginas.** Se elige una semana de 2023 a 2025 y, si se pide, se
  muestra lo que pasó después. 2025 sale de los microdatos; no hay casos por municipio de 2026.
- **Las variables solo usan el pasado.** Una prueba cambia el futuro y comprueba que no varían.
- **Se elige con 2022 y se prueba con 2023-2024.** 2025 es una prueba extra.
- **Una sola definición de "lo esperado" y de brote** para municipios y departamentos: los 5 años
  anteriores, sin excluir años epidémicos. `models/actual.py` (boletín INS 2026) usa otra
  definición; es un análisis aparte que la app no muestra.
- **Contornos.** El archivo no trae códigos: se cruzan por nombre y ubicación (1.121 de 1.122;
  sin contorno, Nuevo Belén de Bajirá). Cada tramo de límite se simplifica una sola vez para los
  dos vecinos, así no quedan huecos; Mapiripana se une a Barrancominas, y San Andrés y
  Providencia van ampliadas en un recuadro.

## Vista Paciente y modelos del primer enfoque

```mermaid
flowchart LR
  S["SIVIGILA"] --> C["sql/casos"] --> GC[("casos_semanales")]
  E["ERA5 + IDEAM"] --> K["sql/clima"] --> GK[("clima_semanal")]
  H["Cohorte clínica"] --> L["sql/clinica"] --> GL[("casos_clinicos")]
  GC --> U[("series_semanales")]
  GK --> U
  U --> M["Modelo B (no se muestra)"]
  GL --> D["sql/brasil"]
  BR["SINAN Brasil"] --> D --> GD[("casos_dengue")]
  GD --> A["Modelo A (experimental)"]
  O["Guía OPS de dengue"] --> PAC["Vista paciente"]
  PAC -- "árbol en triage.py" --> PAC
```

## Decisiones

- **DuckDB para análisis, SQLite para la página web.** DuckDB transforma los datos con SQL; SQLite
  guardaba los preavisos, que quedaron fuera del alcance. La página web no abre la bodega.
- **La página web lee archivos de `data/gold/`.** No entrena ni descarga nada al arrancar.
- **ERA5 para el modelo, IDEAM como complemento.** IDEAM es la fuente que sugiere el reto,
  pero sus estaciones automáticas de Cali tienen huecos largos (en 2023 solo 12 de 52 semanas
  tienen lluvia). La cobertura por año queda en `calidad_clima.md`.
- **Ingreso para equipos de salud.** El historial y el aviso por departamento
  piden cuenta (`acceso.py`); «Tengo dengue» y «Riesgo en mi zona» son públicos.
- **La gravedad sale de reglas, no de un modelo.** El árbol sigue la guía de la OPS para quien ya
  tiene dengue; cada resultado muestra los motivos y las páginas. El Modelo A no interviene.
- **El pronóstico de Cali (no se muestra) se elige con 2023 y se evalúa con 2024.** La alerta de
  brotes se elige con 2022 (arriba). Resultados: [modelos.md](modelos.md).

## Límites conocidos

- El árbol de `triage.py` no lo ha revisado personal de salud, y las pruebas solo comprueban que
  sigue las reglas, no que mejore resultados en pacientes.
- La temperatura IDEAM promedia las estaciones disponibles cada día, que cambian en el tiempo y
  dan valores muy distintos (media mensual cercana a 16 °C a inicios de 2022 y a 28 °C en 2023),
  quizá por la altura de cada estación (sin verificar). La estación `0026055100` promedia 16.9 °C
  y la `0026055120`, 27.4 °C. La `2629700151` registra 0 mm de lluvia en sus 72 días.
  No usarla como serie continua sin elegir estaciones.
- El ingreso es una demo (publicada en Render por HTTPS): un uso real necesita un proveedor de
  identidad.
- En un despliegue gratuito, SQLite se borra cuando el servidor se reinicia.
- La evaluación es retrospectiva: SIVIGILA puede tener ajustes posteriores.
