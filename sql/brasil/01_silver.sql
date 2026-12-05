-- SINAN (Brasil). Códigos: síntoma 1 = sí, 2 = no; prueba 1 = positiva, 2 = negativa.
-- El archivo no trae descartados (CLASSI_FIN = 5), así que la etiqueta sale del laboratorio
-- (diseño de "prueba negativa"):
--   positivo: PCR o NS1 positiva en los días 0 a 5, y clasificado como dengue.
--   negativo: PCR o NS1 negativa en los días 0 a 5, ninguna prueba positiva y no
--             clasificado como dengue.
CREATE OR REPLACE TABLE silver.brasil AS
WITH base AS (
    SELECT
        fila,
        SG_UF_NOT AS uf,
        month(TRY_CAST(DT_NOTIFIC AS DATE)) AS mes,
        -- NU_IDADE_N: el primer dígito es la unidad (4 = años).
        CASE WHEN substr(NU_IDADE_N, 1, 1) = '4'
             THEN TRY_CAST(substr(NU_IDADE_N, 2) AS INTEGER) END AS edad,
        CASE CS_SEXO WHEN 'F' THEN 'F' WHEN 'M' THEN 'M' END AS sexo,
        TRY_CAST(DT_NOTIFIC AS DATE) - TRY_CAST(DT_SIN_PRI AS DATE) AS dias_sintomas,
        si_no_br(FEBRE) AS fiebre,
        si_no_br(CEFALEIA) AS dolor_cabeza,
        si_no_br(DOR_RETRO) AS dolor_ojos,
        greatest(si_no_br(MIALGIA), si_no_br(ARTRALGIA)) AS dolor_muscular,
        si_no_br(NAUSEA) AS nauseas,
        si_no_br(VOMITO) AS vomito,
        si_no_br(EXANTEMA) AS erupcion,
        si_no_br(DIABETES) AS diabetes,
        si_no_br(HIPERTENSA) AS hipertension,
        coalesce(CLASSI_FIN IN ('10', '11', '12'), false) AS es_dengue,
        coalesce(RESUL_NS1 = '1', false) OR coalesce(RESUL_PCR_ = '1', false)
            OR coalesce(RESUL_SORO = '1', false) OR coalesce(RESUL_VI_N = '1', false)
            AS algun_positivo,
        coalesce(TRY_CAST(DT_PCR AS DATE) - TRY_CAST(DT_SIN_PRI AS DATE) BETWEEN 0 AND 5, false)
            AS pcr_temprana,
        coalesce(TRY_CAST(DT_NS1 AS DATE) - TRY_CAST(DT_SIN_PRI AS DATE) BETWEEN 0 AND 5, false)
            AS ns1_temprana,
        RESUL_PCR_ AS pcr,
        RESUL_NS1 AS ns1
    FROM bronze.brasil
)
SELECT
    * EXCLUDE (es_dengue, algun_positivo, pcr_temprana, ns1_temprana, pcr, ns1),
    CASE
        WHEN es_dengue AND pcr_temprana AND pcr = '1' THEN 'pcr_positiva'
        WHEN es_dengue AND ns1_temprana AND ns1 = '1' THEN 'ns1_positiva'
        WHEN NOT es_dengue AND NOT algun_positivo AND pcr_temprana AND pcr = '2'
            THEN 'pcr_negativa'
        WHEN NOT es_dengue AND NOT algun_positivo AND ns1_temprana AND ns1 = '2'
            THEN 'ns1_negativa'
    END AS confirmacion
FROM base;
