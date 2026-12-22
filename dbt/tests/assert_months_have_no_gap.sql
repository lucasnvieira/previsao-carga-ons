-- Every month between the first and the last one is there.
SELECT month_start
FROM (
    SELECT month_start, lead(month_start) OVER (ORDER BY month_start) AS next_month
    FROM {{ ref('sin_monthly_load') }}
)
WHERE next_month <> month_start + INTERVAL 1 MONTH
