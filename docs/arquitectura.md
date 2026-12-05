# Arquitectura

## Alerta de brotes

```mermaid
flowchart LR
  H["SIVIGILA por municipio 2007-2024"] --> T["datos/municipios.py: canal, regla y variables"]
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
- **La misma semana en las tres páginas.** Se elige una semana de 2023 o 2024 y, si se pide, se
  muestra lo que pasó después. No hay datos abiertos por municipio de 2025 ni de 2026.
- **Las variables solo usan el pasado.** Una prueba cambia el futuro y comprueba que no varían.
- **Se elige con 2022 y se prueba con 2023-2024.**
- **Una sola definición de "lo esperado" y de brote** para municipios y departamentos: los 5 años
  anteriores, sin excluir años epidémicos. `models/actual.py` (boletín INS 2026) usa otra
  definición y ya no alimenta ningún mapa; queda solo como contraste.
- **Contornos.** El archivo no trae códigos: se cruzan por nombre y ubicación (1.121 de 1.122;
  sin contorno, Nuevo Belén de Bajirá).

## Vistas Paciente e IPS

```mermaid
flowchart LR
  S["SIVIGILA"] --> C["sql/casos"] --> GC[("casos_semanales")]
  E["ERA5 + IDEAM"] --> K["sql/clima"] --> GK[("clima_semanal")]
  H["Cohorte clínica"] --> L["sql/clinica"] --> GL[("casos_clinicos")]
  GC --> U[("series_semanales")]
  GK --> U
  U --> M["Modelo B"] --> IPS["Vista IPS"]
  GL --> D["sql/brasil"]
  BR["SINAN Brasil"] --> D --> GD[("casos_dengue")]
  GD --> A["Modelo A (experimental)"]
  PAC["Vista paciente"] -- "triage.py" --> PAC
  PAC -- "preaviso voluntario" --> Q[("SQLite: preavisos_demo")]
  Q --> IPS
```

## Decisiones

- **DuckDB para análisis, SQLite para la página web.** DuckDB transforma los datos con SQL; SQLite
  guarda los preavisos que escribe la web. La página web no abre la bodega.
- **La página web lee archivos de `data/gold/`.** No entrena ni descarga nada al arrancar.
- **ERA5 para el modelo, IDEAM como complemento.** IDEAM es la fuente que sugiere el reto,
  pero sus estaciones automáticas de Cali tienen huecos largos (en 2023 solo 12 de 52 semanas
  tienen lluvia). La cobertura por año queda en `calidad_clima.md`.
- **Las reglas de seguridad mandan.** El Modelo A nunca cambia la ruta de atención.
- **El modelo se elige con 2023 y se evalúa con 2024.** Resultados: [modelos.md](modelos.md).

## Límites conocidos

- Las reglas de `triage.py` no han sido revisadas por personal de salud.
- La temperatura IDEAM promedia las estaciones disponibles cada día, que cambian en el tiempo y
  dan valores muy distintos (media mensual cercana a 16 °C a inicios de 2022 y a 28 °C en 2023),
  quizá por la altura de cada estación (sin verificar). La estación `0026055100` promedia 16.9 °C
  y la `0026055120`, 27.4 °C. La `2629700151` registra 0 mm de lluvia en sus 72 días.
  No usarla como serie continua sin elegir estaciones.
- La vista IPS no tiene autenticación.
- En un despliegue gratuito, SQLite se borra cuando el servidor se reinicia.
- La evaluación es retrospectiva: SIVIGILA puede tener ajustes posteriores.
