-- One row per hour and subsystem with a value. The hour skipped when daylight saving time starts comes as an
-- empty row, a missing row or, once (Sul, 04/11/2018), a zero: all three leave the table.
-- Very low values are kept: they are the blackouts of 04/02/2011, 26/10/2012 and 21/03/2018 in the Northeast.
SELECT hour_start, subsystem_id, load_mw
FROM {{ ref('stg_hourly_load') }}
WHERE load_mw > 0
  AND hour_start < CAST('{{ var("hourly_until") }}' AS DATE) + INTERVAL 1 MONTH
