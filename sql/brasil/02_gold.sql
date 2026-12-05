-- Adultos completos de Brasil: tantos como falten para llegar al tamaño pedido
-- (tabla _objetivo), mitad negativos y mitad positivos.
-- Cada positivo sale del mismo estado y mes que un negativo, para que el modelo no aprenda
-- "dónde y cuándo se notificó" en lugar de los síntomas.
CREATE OR REPLACE TABLE silver.brasil_elegibles AS
SELECT *, md5(CAST(fila AS VARCHAR)) AS orden  -- orden aleatorio pero repetible
FROM silver.brasil
WHERE confirmacion IS NOT NULL
  AND edad >= 18
  AND dias_sintomas BETWEEN 0 AND 14
  AND COLUMNS('^(uf|mes|sexo|fiebre|dolor_.*|nauseas|vomito|erupcion|diabetes|hipertension)$')
      IS NOT NULL;

-- Negativos: primero los de PCR (prueba más fiable) y se completa con NS1.
-- En cada estado y mes no entran más negativos que positivos disponibles para emparejar.
CREATE OR REPLACE TABLE silver.brasil_negativos AS
WITH positivos AS (
    SELECT uf, mes, count(*) AS disponibles
    FROM silver.brasil_elegibles
    WHERE confirmacion IN ('pcr_positiva', 'ns1_positiva')
    GROUP BY uf, mes
),
candidatos AS (
    SELECT *, row_number() OVER (
        PARTITION BY uf, mes ORDER BY confirmacion = 'pcr_negativa' DESC, orden
    ) AS puesto
    FROM silver.brasil_elegibles
    WHERE confirmacion IN ('pcr_negativa', 'ns1_negativa')
)
SELECT c.* EXCLUDE (puesto)
FROM candidatos AS c
JOIN positivos USING (uf, mes)
WHERE c.puesto <= positivos.disponibles
ORDER BY c.confirmacion = 'pcr_negativa' DESC, c.orden
LIMIT (SELECT negativos FROM _objetivo);

CREATE OR REPLACE TABLE silver.brasil_positivos AS
WITH cupo AS (
    SELECT uf, mes, count(*) AS cupo FROM silver.brasil_negativos GROUP BY uf, mes
),
candidatos AS (
    SELECT *, row_number() OVER (PARTITION BY uf, mes ORDER BY orden) AS puesto
    FROM silver.brasil_elegibles
    WHERE confirmacion IN ('pcr_positiva', 'ns1_positiva')
)
SELECT c.* EXCLUDE (puesto)
FROM candidatos AS c
JOIN cupo USING (uf, mes)
WHERE c.puesto <= cupo.cupo;
