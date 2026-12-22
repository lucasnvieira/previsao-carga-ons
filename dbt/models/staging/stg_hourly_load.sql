-- Types and names only. Older files write a missing hour as empty text; any other text fails the cast.
SELECT
    trim(id_subsistema)                                        AS subsystem_id,
    CAST(din_instante AS TIMESTAMP)                           AS hour_start,
    CAST(nullif(trim(CAST(val_cargaenergiahomwmed AS VARCHAR)), '') AS DOUBLE) AS load_mw
FROM {{ source('ons', 'hourly') }}
