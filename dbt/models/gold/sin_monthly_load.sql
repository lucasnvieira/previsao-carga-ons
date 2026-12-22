-- The national system (SIN) is the sum of the four subsystems, month by month.
SELECT
    month_start,
    bool_and(is_published)          AS is_published,
    sum(load_mwmed)                 AS load_mwmed,
    max(hours)                      AS hours,
    sum(energy_mwh)                 AS energy_mwh,
    bool_and(includes_mmgd)         AS includes_mmgd
FROM {{ ref('subsystem_monthly_load') }}
GROUP BY month_start
