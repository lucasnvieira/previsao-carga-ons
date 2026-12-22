-- The hour of highest load of the SIN has to be found here, after adding the subsystems of each hour.
SELECT
    hour_start,
    sum(load_mw) AS load_mw
FROM {{ ref('subsystem_hourly_load') }}
GROUP BY hour_start
