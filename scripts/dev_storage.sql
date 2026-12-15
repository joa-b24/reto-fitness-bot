-- 3D. Solo desarrollo vacío con los cuatro perfiles de ensayo. Una sola ejecución.
BEGIN;
DO $$
BEGIN
    IF (SELECT count(*) FROM auth.users) <> 4 OR (SELECT count(*) FROM fitquest.profiles) <> 4
       OR (SELECT count(*) FROM fitquest.profiles p JOIN auth.users u ON p.id=u.id
           WHERE p.active AND lower(u.email) IN ('admin@fitquest.example','demo1@fitquest.example',
                 'demo2@fitquest.example','demo3@fitquest.example')) <> 4
       OR EXISTS (SELECT FROM fitquest.seasons) OR EXISTS (SELECT FROM fitquest.daily_logs)
       OR EXISTS (SELECT FROM fitquest.habits) THEN
        RAISE EXCEPTION 'Se requiere la base de ensayo vacía tras 3C';
    END IF;
END $$;

CREATE ROLE fq_dev_app NOLOGIN NOINHERIT NOBYPASSRLS;
GRANT USAGE ON SCHEMA fitquest TO fq_dev_app;
GRANT SELECT ON fitquest.profiles, fitquest.habits, fitquest.habit_targets,
    fitquest.seasons, fitquest.season_participants TO fq_dev_app;
GRANT SELECT, INSERT, UPDATE ON fitquest.daily_logs, fitquest.habit_entries,
    fitquest.health_measurements, fitquest.point_events TO fq_dev_app;
GRANT INSERT ON fitquest.entry_revisions TO fq_dev_app;

CREATE POLICY dev_identity ON fitquest.profiles FOR SELECT TO fq_dev_app
    USING (active AND id=nullif(current_setting('fitquest.uid',true),'')::uuid);
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['daily_logs','habit_entries','health_measurements','point_events',
                             'entry_revisions','habit_targets','season_participants'] LOOP
        EXECUTE format('CREATE POLICY dev_own ON fitquest.%I TO fq_dev_app
            USING (profile_id IN (SELECT id FROM fitquest.profiles))
            WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles))',t);
    END LOOP;
END $$;
CREATE POLICY dev_catalog ON fitquest.habits FOR SELECT TO fq_dev_app
    USING (EXISTS (SELECT FROM fitquest.profiles));
CREATE POLICY dev_season ON fitquest.seasons FOR SELECT TO fq_dev_app
    USING (id IN (SELECT season_id FROM fitquest.season_participants));
-- check_event_dates bloquea la temporada con FOR SHARE. No admitir cambios de nombre.
GRANT UPDATE(name) ON fitquest.seasons TO fq_dev_app;
CREATE POLICY dev_lock ON fitquest.seasons FOR UPDATE TO fq_dev_app
    USING (id IN (SELECT season_id FROM fitquest.season_participants)) WITH CHECK (false);

INSERT INTO fitquest.seasons(name,starts_on,ends_on)
    VALUES ('Ensayo 3D','2026-01-01','2027-12-31');
INSERT INTO fitquest.season_participants(season_id,profile_id,joined_on)
    SELECT s.id,p.id,s.starts_on FROM fitquest.seasons s CROSS JOIN fitquest.profiles p;
INSERT INTO fitquest.habits(code,label,category)
    SELECT code,initcap(code),'demo' FROM unnest(ARRAY[
        'pasos','ejercicio','tipo_ejercicio','rpe','sesiones','sesion_exterior','foto','sin_azucar',
        'agua','calorias','proteina','comidas','alimentacion','duolingo','lectura','celular',
        'dientes','ducha','sueño','calidad_sueño','siesta','mood']) AS code;
INSERT INTO fitquest.habit_targets(profile_id,habit,validity,direction,target,points,anti_target)
    SELECT id,'pasos','[2026-01-01,2028-01-01)'::daterange,'+',10,8,5 FROM fitquest.profiles;
COMMIT;
