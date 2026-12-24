-- What the panels and the alerts read. Every rule is here once: a panel never repeats a calculation.
-- Hours are Brasília time, as ONS publishes them. "Last 24 hours" and "now" mean the last hour published:
-- ONS publishes the hourly curve about two days later, so nothing here is real time.

-- The limit of the alert: the highest hour of the last complete year.
CREATE OR REPLACE VIEW monitor.load_limit AS
SELECT extract(year FROM hour_start)::int AS limit_year, max(load_mw) AS limit_mw
FROM monitor.sin_hourly
WHERE extract(year FROM hour_start) = (SELECT extract(year FROM max(hour_start)) - 1 FROM monitor.sin_hourly)
GROUP BY 1;

-- Each hour beside the same hour 52 weeks before, so a Monday is compared with a Monday.
CREATE OR REPLACE VIEW monitor.hourly_comparison AS
SELECT
    h.hour_start AT TIME ZONE 'America/Sao_Paulo' AS time,
    h.load_mw,
    p.load_mw  AS load_52_weeks_before,
    l.limit_mw,
    h.load_mw > l.limit_mw AS above_limit
FROM monitor.sin_hourly h
CROSS JOIN monitor.load_limit l
LEFT JOIN monitor.sin_hourly p ON p.hour_start = h.hour_start - INTERVAL '364 days';

-- Month against the official projection. The two ONS sources have different levels, so the mean of the hourly
-- curve is never compared with the projection: an unpublished month is estimated as in src/prepare.py, with the
-- consolidated load of the same month a year before times the growth of the hourly curve (same days and hours).
CREATE OR REPLACE VIEW monitor.monthly_comparison AS
WITH growth AS (
    SELECT
        date_trunc('month', h.hour_start)::date AS month_start,
        avg(h.load_mw) / avg(p.load_mw)         AS ratio,
        count(*)                                AS hours_compared
    FROM monitor.sin_hourly h
    JOIN monitor.sin_hourly p ON p.hour_start = h.hour_start - INTERVAL '1 year'
    GROUP BY 1
)
SELECT
    m.month_start,
    m.month_start::timestamp AT TIME ZONE 'America/Sao_Paulo'                      AS time,
    m.load_mwmed                                                                   AS consolidated_mwmed,
    CASE WHEN NOT m.is_published THEN y.load_mwmed * g.ratio END                   AS estimated_mwmed,
    p.projected_load_mwmed                                                         AS projected_mwmed,
    100 * (g.ratio - 1)                                                            AS hourly_growth_pct,
    100 * (coalesce(m.load_mwmed, y.load_mwmed * g.ratio) / p.projected_load_mwmed - 1) AS vs_projection_pct
FROM monitor.sin_monthly m
JOIN monitor.projection p USING (month_start)
LEFT JOIN monitor.sin_monthly y ON y.month_start = m.month_start - INTERVAL '1 year'
LEFT JOIN growth g ON g.month_start = m.month_start;

-- Health of the data: is it late and is it complete?
CREATE OR REPLACE VIEW monitor.health AS
WITH last AS (SELECT max(hour_start) AS hour_start FROM monitor.sin_hourly)
SELECT
    last.hour_start AT TIME ZONE 'America/Sao_Paulo' AS last_hour,
    extract(epoch FROM now() - (last.hour_start + INTERVAL '1 hour') AT TIME ZONE 'America/Sao_Paulo') / 3600 AS delay_hours,
    (SELECT extract(epoch FROM last.hour_start - date_trunc('month', last.hour_start)) / 3600 + 1 - count(*)
       FROM monitor.sin_hourly WHERE hour_start >= date_trunc('month', last.hour_start)) AS missing_hours,
    (SELECT max(load_mw) FROM monitor.sin_hourly WHERE hour_start > last.hour_start - INTERVAL '24 hours') AS peak_24h_mw,
    (SELECT limit_mw FROM monitor.load_limit) AS limit_mw
FROM last;

-- The three alerts, once: the table on the dashboard and the rules in provisioning/alerting read the same rows,
-- and a rule fires when value > threshold. A late or incomplete number also leads to a wrong decision.
CREATE OR REPLACE VIEW monitor.alert_status AS
SELECT 1 AS position, 'load_above_limit' AS rule, 'Carga acima do limite' AS label, peak_24h_mw AS value, limit_mw AS threshold, 'MW' AS unit FROM monitor.health
UNION ALL SELECT 2, 'data_late', 'Dado atrasado', delay_hours, 72, 'h' FROM monitor.health
UNION ALL SELECT 3, 'missing_hours', 'Horas faltando', missing_hours, 0, '' FROM monitor.health;
