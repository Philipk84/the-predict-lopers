-- Une las dos tablas oro (casos y clima). Entrada del Modelo B.
CREATE OR REPLACE TABLE gold.series_semanales AS
SELECT
    c.cod_municipio,
    CAST(c.ano AS INTEGER) AS ano,
    CAST(c.semana AS INTEGER) AS semana,
    CAST(c.conteo AS INTEGER) AS conteo,
    CAST(k.precipitacion_mm AS DOUBLE) AS precipitacion_mm,
    CAST(k.temperatura_media AS DOUBLE) AS temperatura_media,
    coalesce(CAST(k.dias_clima AS INTEGER), 0) AS dias_clima,
    CAST(k.ideam_precipitacion_mm AS DOUBLE) AS ideam_precipitacion_mm,
    CAST(k.ideam_temperatura_media AS DOUBLE) AS ideam_temperatura_media,
    coalesce(CAST(k.ideam_dias_precipitacion AS INTEGER), 0) AS ideam_dias_precipitacion,
    coalesce(CAST(k.ideam_dias_temperatura AS INTEGER), 0) AS ideam_dias_temperatura
FROM bronze.oro_casos AS c
LEFT JOIN bronze.oro_clima AS k ON c.ano = k.ano AND c.semana = k.semana
ORDER BY ano, semana;
