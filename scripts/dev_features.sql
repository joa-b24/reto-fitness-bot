-- Solo ensayo local posterior a 3D. Nunca usar con datos reales.
BEGIN;
DO $$
BEGIN
    IF (SELECT count(*) FROM fitquest.seasons) <> 1 OR NOT EXISTS
       (SELECT FROM fitquest.seasons WHERE name='Ensayo 3D') OR
       EXISTS (SELECT FROM fitquest.point_events WHERE day >= DATE '2027-01-01') THEN
        RAISE EXCEPTION 'Revisar el historial antes de preparar temporadas de prueba';
    END IF;
END $$;
UPDATE fitquest.seasons SET name='Archivo 2026', ends_on='2026-12-31',status='archived';
INSERT INTO fitquest.seasons(name,starts_on,ends_on,status)
VALUES ('Temporada 2027','2027-01-01','2027-12-31','active');
INSERT INTO fitquest.competition_periods(season_id,position,label,starts_on,ends_on)
SELECT s.id,i, (ARRAY['Enero – febrero','Marzo – abril','Mayo – junio','Julio – agosto',
                       'Septiembre – octubre','Noviembre – diciembre'])[i],
       make_date(2027,i*2-1,1),make_date(2027,i*2,1)+interval '1 month - 1 day'
FROM fitquest.seasons s CROSS JOIN generate_series(1,6) i WHERE s.status='active';
INSERT INTO fitquest.season_participants(season_id,profile_id,joined_on)
SELECT s.id,p.id,s.starts_on FROM fitquest.seasons s CROSS JOIN fitquest.profiles p WHERE s.status='active';
GRANT SELECT ON fitquest.competition_periods TO fq_dev_app;
CREATE POLICY dev_periods ON fitquest.competition_periods FOR SELECT TO fq_dev_app
    USING (season_id IN (SELECT id FROM fitquest.seasons));

-- Solo muestra agregados y alias de participantes de temporadas compartidas.
CREATE FUNCTION fitquest.dev_standings()
RETURNS TABLE (season uuid, period uuid, alias text, total numeric)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
    SELECT c.season_id,c.period_id,p.display_name,c.points
    FROM fitquest.competition_totals c JOIN fitquest.profiles p ON p.id=c.profile_id
    WHERE p.active AND EXISTS (
        SELECT FROM fitquest.season_participants sp JOIN fitquest.profiles me ON me.id=sp.profile_id
        WHERE me.active AND sp.season_id=c.season_id
        AND sp.profile_id=nullif(current_setting('fitquest.uid',true),'')::uuid)
$$;
REVOKE ALL ON FUNCTION fitquest.dev_standings() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION fitquest.dev_standings() TO fq_dev_app;

CREATE FUNCTION fitquest.dev_weekly()
RETURNS TABLE (alias text, total numeric)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
    WITH caller AS (
        SELECT id,date_trunc('week',now() AT TIME ZONE timezone)::date AS monday
        FROM fitquest.profiles WHERE active AND id=nullif(current_setting('fitquest.uid',true),'')::uuid
    ), members AS (
        SELECT DISTINCT sp.profile_id,sp.season_id,c.monday
        FROM caller c JOIN fitquest.season_participants me ON me.profile_id=c.id
        JOIN fitquest.season_participants sp ON sp.season_id=me.season_id
        JOIN fitquest.seasons s ON s.id=sp.season_id
        WHERE s.starts_on<=c.monday+6 AND s.ends_on>=c.monday
    )
    SELECT p.display_name,coalesce(sum(e.points),0)
    FROM members m JOIN fitquest.profiles p ON p.id=m.profile_id AND p.active
    LEFT JOIN fitquest.point_events e ON e.season_id=m.season_id AND e.profile_id=p.id
        AND e.day BETWEEN m.monday AND m.monday+6
    GROUP BY p.id,p.display_name ORDER BY 2 DESC,1
$$;
REVOKE ALL ON FUNCTION fitquest.dev_weekly() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION fitquest.dev_weekly() TO fq_dev_app;

INSERT INTO fitquest.habits(code,label,category)
SELECT code,initcap(code),'demo' FROM unnest(ARRAY[
    'desayuno','snack1','almuerzo','snack2','cena']) code;
GRANT DELETE ON fitquest.habit_entries,fitquest.health_measurements TO fq_dev_app;
GRANT DELETE ON fitquest.point_events TO fq_dev_app;
CREATE POLICY dev_remove_habit ON fitquest.point_events AS RESTRICTIVE FOR DELETE TO fq_dev_app
    USING (origin_type='habit' AND rule_key='demo');

INSERT INTO fitquest.activities(code,name,icon) VALUES
 ('fuerza','Fuerza','dumbbell'), ('correr','Correr','footprints'), ('futbol','Fútbol','football'),
 ('tenis','Tenis','tennis'), ('movilidad','Movilidad','waves'), ('bicicleta','Ciclismo','bike'),
 ('caminar','Caminata','footprints'), ('natacion','Natación','swim');
GRANT SELECT ON fitquest.activities,fitquest.challenges,fitquest.challenge_instances,
 fitquest.achievements,fitquest.reward_catalog,fitquest.bingo_boards,fitquest.bingo_cells TO fq_dev_app;
GRANT SELECT,INSERT,UPDATE ON fitquest.planned_sessions,fitquest.workout_sessions TO fq_dev_app;
GRANT SELECT,INSERT ON fitquest.challenge_results,fitquest.user_achievements,fitquest.reward_assignments TO fq_dev_app;
ALTER TABLE fitquest.workout_sessions ADD COLUMN cancelled boolean NOT NULL DEFAULT false;
ALTER TABLE fitquest.workout_sessions DROP CONSTRAINT workout_sessions_profile_id_planned_id_key;
CREATE UNIQUE INDEX dev_single_workout ON fitquest.workout_sessions(profile_id,planned_id)
 WHERE NOT cancelled;
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['activities','challenges','challenge_instances','achievements',
            'reward_catalog','bingo_boards','bingo_cells'] LOOP
        EXECUTE format('CREATE POLICY dev_catalog ON fitquest.%I FOR SELECT TO fq_dev_app
            USING (EXISTS (SELECT FROM fitquest.profiles))',t);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['planned_sessions','workout_sessions','challenge_results',
                             'user_achievements','reward_assignments'] LOOP
        EXECUTE format('CREATE POLICY dev_own ON fitquest.%I TO fq_dev_app
            USING (profile_id IN (SELECT id FROM fitquest.profiles))
            WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles))',t);
    END LOOP;
END $$;
COMMIT;
