-- Ampliación exclusiva del ensayo. Ejecutar en una transacción.
DO $$
BEGIN
    IF (SELECT count(*) FROM auth.users)<>4 OR
       (SELECT count(*) FROM auth.users WHERE email IN ('admin@fitquest.example','demo1@fitquest.example',
             'demo2@fitquest.example','demo3@fitquest.example'))<>4 OR
       NOT EXISTS (SELECT FROM fitquest.seasons WHERE name='Archivo 2026' AND status='archived'
           AND starts_on='2026-01-01' AND ends_on='2026-12-31') THEN
        RAISE EXCEPTION 'Se requiere el laboratorio ampliado';
    END IF;
END $$;
ALTER TABLE fitquest.daily_logs ADD COLUMN details jsonb NOT NULL DEFAULT '{}';
CREATE TABLE fitquest.diary_preferences (
    profile_id uuid PRIMARY KEY REFERENCES fitquest.profiles,
    habits jsonb NOT NULL CHECK (jsonb_typeof(habits)='array')
);
ALTER TABLE fitquest.diary_preferences ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON fitquest.diary_preferences FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON fitquest.diary_preferences TO fq_dev_app;
CREATE POLICY dev_preferences ON fitquest.diary_preferences TO fq_dev_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles));
GRANT SELECT ON fitquest.checkpoints TO fq_dev_app;
CREATE POLICY dev_checkpoints ON fitquest.checkpoints FOR SELECT TO fq_dev_app
    USING (season_id IN (SELECT id FROM fitquest.seasons) AND
           (profile_id IS NULL OR profile_id IN (SELECT id FROM fitquest.profiles)));
INSERT INTO fitquest.competition_periods(season_id,position,label,starts_on,ends_on)
SELECT id,i, (ARRAY['Enero – febrero','Marzo – abril','Mayo – junio','Julio – agosto',
                     'Septiembre – octubre','Noviembre – diciembre'])[i],
       make_date(2026,i*2-1,1),make_date(2026,i*2,1)+interval '1 month - 1 day'
FROM fitquest.seasons CROSS JOIN generate_series(1,6) i WHERE name='Archivo 2026';
UPDATE fitquest.seasons SET status='active',name='Pretemporada 2026' WHERE name='Archivo 2026';
INSERT INTO fitquest.checkpoints(season_id,due_on,title)
SELECT season_id, ends_on, 'B'||position FROM fitquest.competition_periods p
WHERE NOT EXISTS(SELECT FROM fitquest.checkpoints c WHERE c.season_id=p.season_id);
