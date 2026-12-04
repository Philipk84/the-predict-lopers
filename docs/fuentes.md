# Fuentes: de dónde salen los datos originales

Cada archivo descargado tiene al lado un `*.fuente.json` con la URL, los parámetros y la fecha
exacta de descarga (UTC). Para repetir una descarga: `dengue-ruta download <fuente>`.
Las copias del repositorio se descargaron el 4 de diciembre de 2026.

## Datos que usa el proyecto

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

## Fuentes sugeridas por el reto que aún no usamos

| Fuente | Dónde | Cómo se obtiene |
| --- | --- | --- |
| SIVIGILA, microdatos (un registro por caso) | <https://portalsivigila.ins.gov.co/> | Descarga manual en el buscador de microdatos, por evento y año |
| Boletín Epidemiológico Semanal (INS) | <https://www.ins.gov.co/buscador-eventos/Paginas/Vista-Boletin-Epidemilogico.aspx> | PDF semanal |
| IDEAM, solicitudes y series | <https://atencionciudadano.ideam.gov.co/> | Portal de atención al ciudadano |
