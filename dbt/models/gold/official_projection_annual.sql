-- Yearly values as published in the same document. Same values as OFFICIAL in src/config.py.
SELECT
    CAST(projection_year AS INTEGER)     AS projection_year,
    CAST(projected_load AS DOUBLE)       AS projected_load_mwmed
FROM (VALUES (2026, 84989), (2027, 88785), (2028, 92633), (2029, 97153), (2030, 101946)) AS t(projection_year, projected_load)
