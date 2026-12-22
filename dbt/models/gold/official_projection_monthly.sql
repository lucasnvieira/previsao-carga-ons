-- Official projection of the SIN load, copied from the source document. Same values as OFFICIAL in src/config.py
-- (tests/test_dbt_gold.py compares the two).
WITH published(projection_year, loads) AS (VALUES
    (2026, [84715, 88414, 88283, 85758, 82344, 80122, 78735, 81580, 85118, 87447, 88998, 88687]),
    (2027, [91144, 93777, 92817, 89452, 86663, 84332, 83891, 85698, 88678, 89811, 89705, 89844])
),
months AS (
    SELECT
        make_date(projection_year, CAST(month_number AS INTEGER), 1) AS month_start,
        CAST(loads[month_number] AS DOUBLE)                          AS projected_load_mwmed
    FROM published, generate_series(1, 12) AS t(month_number)
)
SELECT
    month_start,
    projected_load_mwmed,
    day(last_day(month_start)) * 24                        AS hours,
    projected_load_mwmed * day(last_day(month_start)) * 24 AS projected_energy_mwh
FROM months
