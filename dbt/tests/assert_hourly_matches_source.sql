-- Recomputes the hourly SIN from the ONS files. Catches lost hours, and years lost by a filter on the published name.
WITH source_files AS (
    SELECT CAST(din_instante AS TIMESTAMP) AS hour_start,
           sum(TRY_CAST(CAST(val_cargaenergiahomwmed AS VARCHAR) AS DOUBLE)) AS load_mw
    FROM {{ source('ons', 'hourly') }}
    WHERE TRY_CAST(CAST(val_cargaenergiahomwmed AS VARCHAR) AS DOUBLE) > 0
    GROUP BY 1
    HAVING count(*) = 4
)
SELECT hour_start, s.load_mw AS in_files, g.load_mw AS in_gold
FROM source_files AS s
FULL JOIN {{ ref('sin_hourly_load') }} AS g USING (hour_start)
WHERE hour_start < CAST('{{ var("hourly_until") }}' AS DATE) + INTERVAL 1 MONTH
  AND (s.load_mw IS NULL OR g.load_mw IS NULL OR abs(s.load_mw - g.load_mw) > 1e-6)
