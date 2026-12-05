# Arquitectura

## Alerta de brotes

```mermaid
flowchart LR
  H["SIVIGILA por municipio 2007-2024"] --> T["datos/municipios.py: canal y variables"]
  T --> B["models/brote.py"] --> PM["Página Mapa (historial)"]
  H --> A["models/actual.py"]
  BO["Boletín INS 47, tabla 13"] --> A --> PH["Página Hoy"]
  G["Contornos geoBoundaries"] --> M["datos/mapa.py"] --> PM
  M --> PH
```

- **Dos niveles.** Por municipio se demuestra el método con años completos; por departamento se
  estima el presente, porque lo más reciente disponible es el boletín.
- **Las variables solo usan el pasado.** Una prueba cambia el futuro y comprueba que no varían.
- **Se elige con 2022 y se prueba con 2023-2024.**
- **Dos definiciones de "lo esperado".** Municipios: los 5 años anteriores. Departamentos: 5 años
  que terminan dos años antes (falta 2025), sin el más alto.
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
  O["Guía OPS de dengue"] --> PAC["Vista paciente"]
  PAC -- "árbol en triage.py" --> PAC
  PAC -- "preaviso voluntario" --> Q[("SQLite: preavisos_demo")]
  Q --> IPS
```

## Decisiones

- **DuckDB para análisis, SQLite para la app.** DuckDB transforma los datos con SQL; SQLite
  guarda los preavisos que escribe la web. La app no abre la bodega.
- **La app lee archivos de `data/gold/`.** No entrena ni descarga nada al arrancar.
- **ERA5 para el modelo, IDEAM como complemento.** IDEAM es la fuente que sugiere el reto,
  pero sus estaciones automáticas de Cali tienen huecos largos (en 2023 solo 12 de 52 semanas
  tienen lluvia). La cobertura por año queda en `calidad_clima.md`.
- **Ingreso para equipos de salud.** El historial, el aviso por departamento y el tablero IPS
  piden cuenta (`acceso.py`); «Tengo dengue» y «Riesgo en mi zona» son públicos.
- **La gravedad sale de reglas, no de un modelo.** El árbol sigue la guía de la OPS para quien ya
  tiene dengue; cada resultado muestra los motivos y las páginas. El Modelo A no interviene.
- **El modelo se elige con 2023 y se evalúa con 2024.** Resultados: [modelos.md](modelos.md).

## Límites conocidos

- El árbol de `triage.py` no lo ha revisado personal de salud, y las pruebas solo comprueban que
  sigue las reglas, no que mejore resultados en pacientes.
- La temperatura IDEAM promedia las estaciones disponibles cada día, que cambian en el tiempo y
  dan valores muy distintos (media mensual cercana a 16 °C a inicios de 2022 y a 28 °C en 2023),
  quizá por la altura de cada estación (sin verificar). La estación `0026055100` promedia 16.9 °C
  y la `0026055120`, 27.4 °C. La `2629700151` registra 0 mm de lluvia en sus 72 días.
  No usarla como serie continua sin elegir estaciones.
- El ingreso es una demo local: para publicarla hace falta HTTPS y un proveedor de identidad.
- En un despliegue gratuito, SQLite se borra cuando el servidor se reinicia.
- La evaluación es retrospectiva: SIVIGILA puede tener ajustes posteriores.
