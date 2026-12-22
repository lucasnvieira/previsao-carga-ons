-- One row per month and subsystem. A month counts as published only when the four subsystems have a value:
-- ONS fills the months ahead with zeros, and a zero is "not published yet", never a load of zero.
WITH months AS (
    SELECT
        month_start,
        subsystem_id,
        load_mwmed,
        month_start <= CAST('{{ var("load_until") }}' AS DATE)
            AND count(*) FILTER (WHERE load_mwmed > 0) OVER (PARTITION BY month_start) = 4 AS is_published
    FROM {{ ref('stg_monthly_load') }}
    WHERE month_start <= CAST('{{ var("hourly_until") }}' AS DATE)
)
SELECT
    month_start,
    subsystem_id,
    is_published,
    CASE WHEN is_published THEN load_mwmed END AS load_mwmed
FROM months
