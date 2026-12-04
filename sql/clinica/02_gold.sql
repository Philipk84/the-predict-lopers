-- Una fila por persona adulta con etiqueta conocida.
-- temperatura = 36.0 se repite demasiado: se marca, no se corrige.
CREATE OR REPLACE TABLE gold.casos_clinicos AS
SELECT
    *,
    CAST(temperatura = 36.0 AS INTEGER) AS temperatura_dudosa
FROM silver.clinica
WHERE dengue IS NOT NULL AND edad >= 18
ORDER BY id;
