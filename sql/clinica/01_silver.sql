-- 'Yes' -> 1, 'No' -> 0, cualquier otra cosa -> NULL (desconocido no es "no").
CREATE OR REPLACE MACRO si_no(value) AS (
    CASE lower(trim(value)) WHEN 'yes' THEN 1 WHEN 'no' THEN 0 END
);

-- Solo variables disponibles al consultar. Quedan fuera pruebas de laboratorio, serotipo,
-- diagnóstico clínico y desenlace: filtrarían la respuesta al modelo.
CREATE OR REPLACE TABLE silver.clinica AS
SELECT
    CAST("PEID" AS INTEGER) AS id,
    CASE trim("ConfirmDengue_YesNo_FourCriteria")
        WHEN 'Confirmed dengue' THEN 1
        WHEN 'No dengue' THEN 0
    END AS dengue,
    CAST(floor(CAST("AgeEnrol" AS DOUBLE)) AS INTEGER) AS edad,
    CASE "Gender" WHEN 'Female' THEN 'F' WHEN 'Male' THEN 'M' END AS sexo,
    CAST(CAST("Exact_Days_fever" AS DOUBLE) AS INTEGER) AS dias_sintomas,
    CAST("VitalSign_Temp" AS DOUBLE) AS temperatura,
    si_no("CNS_headache") AS dolor_cabeza,
    si_no("CNS_retro_orbital_pain") AS dolor_ojos,
    greatest(si_no("MS_myalgia"), si_no("MS_arthralgia")) AS dolor_muscular,
    si_no("GIT_nausea") AS nauseas,
    si_no("Cutaneous_rash") AS erupcion,
    si_no("GIT_vomiting") AS vomito,
    si_no("GIT_abdominal_pain") AS dolor_abdominal,
    si_no("Hema_bleeding_tendency") AS sangrado,
    si_no("Resp_dyspnea") AS dificultad_respirar,
    si_no("CC_chills_rigor") AS escalofrios,
    si_no("GIT_diarrhea") AS diarrea,
    si_no("Resp_cough") AS tos,
    si_no("Resp_sore_throat") AS dolor_garganta,
    si_no("Resp_runny_nose") AS secrecion_nasal,
    si_no("PastHO_diabetes") AS diabetes,
    si_no("PastHO_hypertension") AS hipertension
FROM bronze.clinica;
