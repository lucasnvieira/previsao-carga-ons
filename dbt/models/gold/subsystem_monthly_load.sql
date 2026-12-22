-- Load in MWmed is an average power: it adds up over subsystems and never over time.
-- energy_mwh (load x hours) adds up over both, so every average comes from sum(energy) / hours.
SELECT
    m.month_start,
    m.subsystem_id,
    s.subsystem_name,
    m.is_published,
    m.load_mwmed,
    CASE WHEN m.is_published THEN day(last_day(m.month_start)) * 24 END                AS hours,
    CASE WHEN m.is_published THEN m.load_mwmed * day(last_day(m.month_start)) * 24 END AS energy_mwh,
    m.month_start >= CAST('{{ var("mmgd_from") }}' AS DATE)                            AS includes_mmgd
FROM {{ ref('monthly_load') }} AS m
JOIN {{ ref('subsystems') }} AS s USING (subsystem_id)
