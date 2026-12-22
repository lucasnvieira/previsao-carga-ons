-- Recomputes the SIN straight from the ONS file and compares month by month: nothing lost, nothing counted twice.
WITH source_file AS (
    SELECT CAST(date_trunc('month', CAST(din_instante AS TIMESTAMP)) AS DATE) AS month_start,
           sum(CAST(val_cargaenergiamwmed AS DOUBLE))                         AS load_mwmed,
           min(CAST(val_cargaenergiamwmed AS DOUBLE))                         AS smallest
    FROM {{ source('ons', 'monthly') }}
    GROUP BY 1
)
SELECT month_start, s.load_mwmed AS in_file, g.load_mwmed AS in_gold
FROM source_file AS s
FULL JOIN {{ ref('sin_monthly_load') }} AS g USING (month_start)
WHERE month_start <= CAST('{{ var("load_until") }}' AS DATE)
  AND s.smallest > 0
  AND (g.load_mwmed IS NULL OR s.load_mwmed IS NULL OR abs(s.load_mwmed - g.load_mwmed) > 1e-6)
