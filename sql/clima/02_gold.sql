CREATE OR REPLACE TABLE gold.clima_semanal AS
SELECT
    coalesce(e.ano, i.ano) AS ano,
    coalesce(e.semana, i.semana) AS semana,
    e.precipitacion_mm,
    e.temperatura_media,
    coalesce(least(e.dias_con_precipitacion, e.dias_con_temperatura), 0) AS dias_clima,
    i.precipitacion_mm AS ideam_precipitacion_mm,
    i.temperatura_media AS ideam_temperatura_media,
    coalesce(i.dias_precipitacion, 0) AS ideam_dias_precipitacion,
    coalesce(i.dias_temperatura, 0) AS ideam_dias_temperatura
FROM silver.era5_semanal AS e
FULL OUTER JOIN silver.ideam_semanal AS i ON e.ano = i.ano AND e.semana = i.semana
ORDER BY ano, semana;
