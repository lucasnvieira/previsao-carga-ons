-- At most one missing hour per year (start of daylight saving time), plus the three days that ONS never published.
WITH expected AS (
    SELECT h AS hour_start
    FROM (SELECT min(hour_start) AS first_hour, max(hour_start) AS last_hour FROM {{ ref('sin_hourly_load') }}) AS span,
         generate_series(first_hour, last_hour, INTERVAL 1 HOUR) AS t(h)
)
SELECT year(hour_start) AS load_year, count(*) AS missing_hours
FROM expected
ANTI JOIN {{ ref('sin_hourly_load') }} USING (hour_start)
WHERE CAST(hour_start AS DATE) NOT IN ('2013-12-01', '2014-02-01', '2015-04-09')
GROUP BY 1
HAVING count(*) > 1
