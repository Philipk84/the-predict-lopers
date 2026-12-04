-- Una fila por municipio, año y semana epidemiológica.
CREATE OR REPLACE TABLE silver.casos_semanales AS
SELECT
    dane_code(cod_mun_o, 5) AS cod_municipio,
    CAST(clean_code(ano) AS INTEGER) AS ano,
    CAST(clean_code(semana) AS INTEGER) AS semana,
    CAST(sum(CAST(conteo AS INTEGER)) AS INTEGER) AS conteo
FROM bronze.sivigila
WHERE clean_code(cod_eve) = '210'
GROUP BY ALL;
