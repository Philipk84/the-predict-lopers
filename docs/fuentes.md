# Fuentes: de dónde salen los datos originales

Cada archivo descargado tiene al lado un `*.fuente.json` con la URL, los parámetros y la fecha
exacta de descarga (UTC). Para repetir una descarga: `dengue-ruta download <fuente>`.
Las copias del repositorio se descargaron el 4 de diciembre de 2026.

## Datos que usa el proyecto

### SIVIGILA: casos semanales de dengue por municipio, 2007-2024

- Histórico 2007-2022: <https://www.datos.gov.co/d/4hyg-wa9d>
- Reciente 2022-2024: <https://www.datos.gov.co/d/wns8-p38i> (se usa desde 2023)
- En el repo: `data/raw/municipios/`. Eventos 210 (dengue) y 220 (dengue grave)
- Comando: `python -m dengue_ruta.extract.sivigila_municipios`
- Comprobación: 2022 está en ambos conjuntos y suma lo mismo, 67.031 casos
- Se descartan 11.413 casos sin municipio identificado (0,7 %)

### SIVIGILA: microdatos de dengue de 2025 (Portal Sivigila)

- <https://portalsivigila.ins.gov.co/Paginas/Buscador.aspx>, evento 210, año 2025 (descarga manual)
- Comando: `python -m dengue_ruta.extract.microdatos Datos_2025_210.xlsx`
- En el repo solo quedan los conteos por semana y municipio
  (`data/raw/municipios/dengue_municipios_2025.csv`); el archivo con un registro por persona no
- 120.564 registros; se omiten 281 de personas contagiadas en el exterior: 120.283 casos.
  No incluye dengue grave (220)
- No se pudo cruzar con datos.gov.co en un año común. Hasta la semana 47 el archivo suma unos
  109.600 casos de dengue y el boletín 47 de 2026 informa 116.392 (210 y 220) para 2025

### DIVIPOLA: códigos y coordenadas de municipios

- <https://www.datos.gov.co/d/gdxc-w37w> (DANE). En el repo: `data/raw/municipios/divipola.csv`

### Boletín Epidemiológico Semanal 47 de 2026 (INS)

- <https://www.ins.gov.co/buscador-eventos/BoletinEpidemiologico/2026_Boletin_epidemiologico_semana_47.pdf>
- Tabla 13 (página 22 del PDF): casos por departamento y distrito, semanas 39-42 y 43-46
- Tabla 14: situación de cada territorio, usada solo para comparar
- En el repo: `data/raw/boletin/`. El programa comprueba que las filas sumen el total nacional
- Las cifras son preliminares

### Boletines 39 y 43 de 2026 (INS), para validar

- <https://www.ins.gov.co/buscador-eventos/BoletinEpidemiologico/2026_Boletin_epidemiologico_semana_39.pdf>
  (tabla 16, página 30; datos hasta la semana 38)
- <https://www.ins.gov.co/buscador-eventos/BoletinEpidemiologico/2026_Boletin_epidemiologico_semana_43.pdf>
  (tabla 18, página 31; datos hasta la semana 42)
- En el repo: `boletin_2026_se39_casos.csv` y `se43` en `data/raw/boletin/`. Los PDF no se suben.
- Para extraerlos de nuevo, ponga los PDF en esa carpeta y ejecute
  `python -m dengue_ruta.extract.boletin --anteriores`

### Contornos municipales (geoBoundaries)

- <https://www.geoboundaries.org> · Colombia ADM2, límites del DANE de 2020, CC BY 4.0
- En el repo: `data/raw/mapa/` (original) y `data/gold/brote/municipios.geojson` (aligerado)
- Comandos: `python -m dengue_ruta.extract.limites` y `python -m dengue_ruta.datos.mapa`

### SIVIGILA: casos semanales de dengue en Cali

- Ficha: <https://www.datos.gov.co/d/wns8-p38i>
- Descarga directa: <https://www.datos.gov.co/resource/wns8-p38i.csv?cod_eve=210&cod_mun_o=76001>
- En el repo: `data/raw/sivigila_cali.csv` (156 semanas, 2022 a 2024)
- Comando: `dengue-ruta download sivigila`
- Publica: Instituto Nacional de Salud (INS), datos abiertos

### IDEAM: lluvia y temperatura observadas

- Lluvia: <https://www.datos.gov.co/d/s54a-sgyg>
- Temperatura: <https://www.datos.gov.co/d/sbwg-7ju4>
- En el repo: `data/raw/ideam_cali_diario.csv`. **No es el dato crudo:** el servidor entrega la
  suma diaria de lluvia y el promedio diario de temperatura por estación de Cali.
- Comando: `dengue-ruta download ideam` (tarda varios minutos)
- Publica: IDEAM, datos abiertos

### ERA5 por Open-Meteo: clima sin huecos

- Documentación: <https://open-meteo.com/en/docs/historical-weather-api>
- Descarga directa: <https://archive-api.open-meteo.com/v1/archive?latitude=3.4516&longitude=-76.5320&start_date=2021-12-01&end_date=2024-12-31&daily=temperature_2m_mean,precipitation_sum&timezone=America%2FBogota&models=era5>
- En el repo: `data/raw/era5_cali.csv` (1.127 días)
- Comando: `dengue-ruta download era5`
- Atribución: Open-Meteo (CC BY 4.0), reanálisis ERA5 de Copernicus / ECMWF

### Experimento con clima y población

- NASA POWER, lluvia y temperatura diarias: <https://power.larc.nasa.gov/> · 195 celdas,
  2007-2024, resumidas por semana en `data/raw/clima_nasa/`
  (`python -m dengue_ruta.extract.nasa_power`)
- DANE, proyecciones de población municipal:
  <https://www.dane.gov.co/index.php/estadisticas-por-tema/demografia-y-poblacion/proyecciones-de-poblacion>
  · en `data/raw/poblacion/` (`python -m dengue_ruta.extract.poblacion`)
- No los usa la app: solo el experimento de [modelos.md](modelos.md)

### Cohorte clínica de adultos con fiebre (Malasia)

- Estudio original: Ngim CF, Husain SMT, Hassan SS, et al. (2021). *Rapid testing requires
  clinical evaluation for accurate diagnosis of dengue disease: A passive surveillance study in
  Southern Malaysia.* PLoS Negl Trop Dis 15(5): e0009445.
  <https://journals.plos.org/plosntds/article?id=10.1371/journal.pntd.0009445>
- Copia de donde se descargó:
  <https://raw.githubusercontent.com/ciaran-evans/dengue-generalizability/main/data/set-05/dengue-data-05.xls>
- En el repo: `data/raw/clinica/dengue-data-05.xls` (368 personas) y la versión limpia
  `data/gold/clinica/casos_clinicos.csv` (361 adultos)
- Comando: `dengue-ruta download cohort`
- **Condiciones de uso:** el artículo declara que los datos de pacientes se anonimizaron, que
  están en el manuscrito y su material suplementario, y publica el artículo bajo CC0. PLOS usa
  CC BY 4.0 por defecto. No verificamos la licencia propia del archivo suplementario, y el
  repositorio de GitHub de donde se copió no tiene licencia. Citar siempre a los autores y no
  intentar identificar a nadie.

### SINAN: notificaciones de dengue de Brasil, 2026

- Publica: Ministerio de Salud de Brasil. Portal de datos abiertos:
  <https://opendatasus.saude.gov.br/dataset/>
- Archivo usado: `DENGBR26.csv` (509.493 notificaciones, del 4 de enero al 22 de noviembre de
  2026). **Falta anotar el enlace exacto de donde se descargó.**
- Dónde ponerlo: `data/raw/brasil/DENGBR26.csv`. Pesa 136 MB y no está en git.
- En el repo: solo la muestra sin identificadores, `data/gold/clinica/casos_dengue.csv`
  (4.638 adultos de Brasil y 361 de Malasia)
- Comando: `dengue-ruta run dengue`
- El archivo no trae casos descartados (`CLASSI_FIN` = 5).

### Guía clínica de dengue (OPS)

- Organización Panamericana de la Salud. *Dengue: guías para la atención de enfermos en la
  Región de las Américas.* 2.ª ed. Washington, DC: OPS, 2016. ISBN 978-92-75-31890-4.
- Uso: criterios de los grupos A, B1, B2 y C y recomendaciones de la vista paciente, redactadas
  con palabras propias. La guía tiene derechos reservados y **no** se incluye en el repositorio.

## Fuentes sugeridas por el reto que aún no usamos

| Fuente | Dónde | Cómo se obtiene |
| --- | --- | --- |
| SIVIGILA, microdatos (un registro por caso) | <https://portalsivigila.ins.gov.co/> | Descarga manual en el buscador de microdatos, por evento y año |
| Boletín Epidemiológico Semanal (INS) | <https://www.ins.gov.co/buscador-eventos/Paginas/Vista-Boletin-Epidemilogico.aspx> | PDF semanal |
| IDEAM, solicitudes y series | <https://atencionciudadano.ideam.gov.co/> | Portal de atención al ciudadano |
