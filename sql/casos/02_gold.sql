CREATE OR REPLACE TABLE gold.casos_semanales AS
SELECT
    cod_municipio,
    ano,
    semana,
    first_epi_week_start(ano) + CAST(7 * (semana - 1) AS INTEGER) AS fecha_inicio,
    conteo
FROM silver.casos_semanales
ORDER BY cod_municipio, ano, semana;
