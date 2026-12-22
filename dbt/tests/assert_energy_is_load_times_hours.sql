-- The energy has to give the load back, with the real hours of each month (leap years included).
SELECT month_start, subsystem_id
FROM {{ ref('subsystem_monthly_load') }}
WHERE is_published
  AND (hours <> date_diff('hour', CAST(month_start AS TIMESTAMP), CAST(month_start + INTERVAL 1 MONTH AS TIMESTAMP))
       OR abs(energy_mwh / hours - load_mwmed) > 1e-9)
