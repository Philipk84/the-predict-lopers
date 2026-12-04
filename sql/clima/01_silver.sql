-- ERA5 por semana epidemiológica (domingo a sábado).
CREATE OR REPLACE TABLE silver.era5_semanal AS
SELECT
    epi_year(CAST(fecha AS DATE)) AS ano,
    epi_week(CAST(fecha AS DATE)) AS semana,
    round(sum(CAST(precipitacion_mm AS DECIMAL(12, 4))), 2) AS precipitacion_mm,
    round(avg(CAST(temperatura_media AS DECIMAL(8, 4))), 2) AS temperatura_media,
    count(precipitacion_mm) AS dias_con_precipitacion,
    count(temperatura_media) AS dias_con_temperatura
FROM bronze.era5
GROUP BY ALL;

-- IDEAM: se marcan lecturas dudosas, no se borran.
CREATE OR REPLACE TABLE silver.ideam_diario AS
SELECT
    variable,
    codigoestacion,
    CAST(fecha AS DATE) AS fecha,
    CAST(valor AS DECIMAL(14, 4)) AS valor,
    CAST(n_lecturas AS INTEGER) AS n_lecturas,
    CASE
        WHEN variable = 'precipitacion' THEN CAST(valor AS DOUBLE) NOT BETWEEN 0 AND 300
        ELSE CAST(valor AS DOUBLE) NOT BETWEEN 5 AND 45
    END AS dudosa
FROM bronze.ideam;

-- Promedio entre estaciones por día y luego agregado semanal, sin lecturas dudosas.
CREATE OR REPLACE TABLE silver.ideam_semanal AS
WITH diario AS (
    SELECT
        variable,
        fecha,
        CAST(avg(valor) AS DECIMAL(14, 4)) AS valor
    FROM silver.ideam_diario
    WHERE NOT dudosa
    GROUP BY ALL
)

SELECT
    epi_year(fecha) AS ano,
    epi_week(fecha) AS semana,
    round(sum(valor) FILTER (WHERE variable = 'precipitacion'), 2) AS precipitacion_mm,
    round(avg(valor) FILTER (WHERE variable = 'temperatura'), 2) AS temperatura_media,
    count(*) FILTER (WHERE variable = 'precipitacion') AS dias_precipitacion,
    count(*) FILTER (WHERE variable = 'temperatura') AS dias_temperatura
FROM diario
GROUP BY ALL;
