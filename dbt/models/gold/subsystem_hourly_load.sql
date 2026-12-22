-- Only hours in which the four subsystems have a value, so any sum over subsystems is the whole system.
SELECT
    h.hour_start,
    h.subsystem_id,
    s.subsystem_name,
    h.load_mw
FROM {{ ref('hourly_load') }} AS h
JOIN {{ ref('subsystems') }} AS s USING (subsystem_id)
QUALIFY count(*) OVER (PARTITION BY h.hour_start) = 4
