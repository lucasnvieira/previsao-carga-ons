-- Each month weighs by its hours, as in the official projection: energy of the year divided by its hours.
SELECT
    CAST(year(month_start) AS INTEGER)              AS load_year,
    CAST(count(*) FILTER (WHERE is_published) AS INTEGER) AS months_published,
    count(*) FILTER (WHERE is_published) = 12       AS is_complete,
    sum(energy_mwh) / sum(hours)                    AS load_mwmed,
    sum(energy_mwh)                                 AS energy_mwh
FROM {{ ref('sin_monthly_load') }}
GROUP BY load_year
