-- The document publishes months and years. The months weighted by their hours must give the published year.
SELECT projection_year
FROM {{ ref('official_projection_annual') }} AS a
JOIN (
    SELECT year(month_start) AS projection_year, sum(projected_energy_mwh) / sum(hours) AS from_months
    FROM {{ ref('official_projection_monthly') }}
    GROUP BY 1
) AS m USING (projection_year)
WHERE round(from_months) <> projected_load_mwmed
