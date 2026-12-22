-- One name per subsystem. The hourly file calls SE "SUDESTE" until 2025 and "SUDESTE/CENTRO-OESTE" in 2026,
-- so a filter by the published name silently drops years: join by the code and take the name from here.
SELECT * FROM (VALUES
    ('N',  'Norte'),
    ('NE', 'Nordeste'),
    ('S',  'Sul'),
    ('SE', 'Sudeste/Centro-Oeste')
) AS t(subsystem_id, subsystem_name)
