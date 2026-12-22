-- Types and names only. The codes N and S come with a trailing space in this file.
-- The cast fails on any text that is not a number, instead of hiding it.
SELECT
    trim(id_subsistema)                                        AS subsystem_id,
    CAST(date_trunc('month', CAST(din_instante AS TIMESTAMP)) AS DATE) AS month_start,
    CAST(val_cargaenergiamwmed AS DOUBLE)                     AS load_mwmed
FROM {{ source('ons', 'monthly') }}
