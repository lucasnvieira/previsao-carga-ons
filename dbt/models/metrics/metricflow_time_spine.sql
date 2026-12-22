-- One row per day, from the first year of the series to the last projected month.
SELECT CAST(d AS DATE) AS date_day
FROM generate_series(TIMESTAMP '2000-01-01', TIMESTAMP '2027-12-31', INTERVAL 1 DAY) AS t(d)
