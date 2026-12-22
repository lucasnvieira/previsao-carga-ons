-- A month is either published for the four subsystems, with load above zero, or empty for the four.
SELECT month_start
FROM {{ ref('subsystem_monthly_load') }}
GROUP BY month_start
HAVING count(*) <> 4
    OR count(DISTINCT is_published) <> 1
    OR count(*) FILTER (WHERE is_published AND coalesce(load_mwmed, 0) <= 0) > 0
    OR count(*) FILTER (WHERE NOT is_published AND (load_mwmed IS NOT NULL OR hours IS NOT NULL OR energy_mwh IS NOT NULL)) > 0
