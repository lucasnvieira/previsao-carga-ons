-- The hourly curve and the consolidated month measure different things, but close ones. A gap above 10% in a month
-- with all its hours means a wrong sum, a wrong unit or a missing subsystem, not a difference of definition.
WITH hourly AS (
    SELECT CAST(date_trunc('month', hour_start) AS DATE) AS month_start, avg(load_mw) AS load_mw, count(*) AS n
    FROM {{ ref('sin_hourly_load') }}
    GROUP BY 1
)
SELECT month_start, h.load_mw, m.load_mwmed
FROM hourly AS h
JOIN {{ ref('sin_monthly_load') }} AS m USING (month_start)
WHERE m.is_published
  AND h.n >= m.hours - 25
  AND abs(h.load_mw / m.load_mwmed - 1) > 0.10
