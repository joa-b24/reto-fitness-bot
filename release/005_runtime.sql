-- Base nueva tras 001-004. Los nombres de función y la clave interna de
-- puntuación se conservan para compartir el motor existente.
REVOKE ALL ON SCHEMA fitquest FROM authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA fitquest FROM authenticated;
CREATE ROLE fq_app NOLOGIN NOINHERIT NOBYPASSRLS;
GRANT USAGE ON SCHEMA fitquest TO fq_app;
GRANT SELECT ON fitquest.profiles, fitquest.habits, fitquest.habit_targets,
    fitquest.seasons, fitquest.season_participants TO fq_app;
GRANT SELECT, INSERT, UPDATE ON fitquest.daily_logs, fitquest.habit_entries,
    fitquest.health_measurements, fitquest.point_events TO fq_app;
GRANT INSERT ON fitquest.entry_revisions TO fq_app;

CREATE POLICY dev_identity ON fitquest.profiles FOR SELECT TO fq_app
    USING (active AND id=nullif(current_setting('fitquest.uid',true),'')::uuid);
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['daily_logs','habit_entries','health_measurements','point_events',
                             'entry_revisions','habit_targets','season_participants'] LOOP
        EXECUTE format('CREATE POLICY dev_own ON fitquest.%I TO fq_app
            USING (profile_id IN (SELECT id FROM fitquest.profiles))
            WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles))',t);
    END LOOP;
END $$;
CREATE POLICY dev_catalog ON fitquest.habits FOR SELECT TO fq_app
    USING (EXISTS (SELECT FROM fitquest.profiles));
CREATE POLICY dev_season ON fitquest.seasons FOR SELECT TO fq_app
    USING (id IN (SELECT season_id FROM fitquest.season_participants));
-- check_event_dates bloquea la temporada con FOR SHARE. No admitir cambios de nombre.
GRANT UPDATE(name) ON fitquest.seasons TO fq_app;
CREATE POLICY dev_lock ON fitquest.seasons FOR UPDATE TO fq_app
    USING (id IN (SELECT season_id FROM fitquest.season_participants)) WITH CHECK (false);

INSERT INTO fitquest.habits(code,label,category)
    SELECT code,initcap(code),'base' FROM unnest(ARRAY[
        'pasos','ejercicio','tipo_ejercicio','rpe','sesiones','sesion_exterior','foto','sin_azucar',
        'agua','calorias','proteina','comidas','alimentacion','duolingo','lectura','celular',
        'dientes','ducha','sueño','calidad_sueño','siesta','mood']) AS code;

GRANT SELECT ON fitquest.competition_periods TO fq_app;
CREATE POLICY dev_periods ON fitquest.competition_periods FOR SELECT TO fq_app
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
GRANT EXECUTE ON FUNCTION fitquest.dev_standings() TO fq_app;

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
GRANT EXECUTE ON FUNCTION fitquest.dev_weekly() TO fq_app;

INSERT INTO fitquest.habits(code,label,category)
SELECT code,initcap(code),'base' FROM unnest(ARRAY[
    'desayuno','snack1','almuerzo','snack2','cena']) code;
GRANT DELETE ON fitquest.habit_entries,fitquest.health_measurements TO fq_app;
GRANT DELETE ON fitquest.point_events TO fq_app;
CREATE POLICY dev_remove_habit ON fitquest.point_events AS RESTRICTIVE FOR DELETE TO fq_app
    USING (origin_type='habit' AND rule_key='demo');

INSERT INTO fitquest.activities(code,name,icon) VALUES
 ('fuerza','Fuerza','dumbbell'), ('correr','Correr','footprints'), ('futbol','Fútbol','football'),
 ('tenis','Tenis','tennis'), ('movilidad','Movilidad','waves'), ('bicicleta','Ciclismo','bike'),
 ('caminar','Caminata','footprints'), ('natacion','Natación','swim');
GRANT SELECT ON fitquest.activities,fitquest.challenges,fitquest.challenge_instances,
 fitquest.achievements,fitquest.reward_catalog,fitquest.bingo_boards,fitquest.bingo_cells TO fq_app;
GRANT SELECT,INSERT,UPDATE ON fitquest.planned_sessions,fitquest.workout_sessions TO fq_app;
GRANT SELECT,INSERT ON fitquest.challenge_results,fitquest.user_achievements,fitquest.reward_assignments TO fq_app;
ALTER TABLE fitquest.workout_sessions ADD COLUMN cancelled boolean NOT NULL DEFAULT false;
ALTER TABLE fitquest.workout_sessions DROP CONSTRAINT workout_sessions_profile_id_planned_id_key;
CREATE UNIQUE INDEX dev_single_workout ON fitquest.workout_sessions(profile_id,planned_id)
 WHERE NOT cancelled;
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['activities','challenges','challenge_instances','achievements',
            'reward_catalog','bingo_boards','bingo_cells'] LOOP
        EXECUTE format('CREATE POLICY dev_catalog ON fitquest.%I FOR SELECT TO fq_app
            USING (EXISTS (SELECT FROM fitquest.profiles))',t);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['planned_sessions','workout_sessions','challenge_results',
                             'user_achievements','reward_assignments'] LOOP
        EXECUTE format('CREATE POLICY dev_own ON fitquest.%I TO fq_app
            USING (profile_id IN (SELECT id FROM fitquest.profiles))
            WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles))',t);
    END LOOP;
END $$;

GRANT SELECT,INSERT ON fitquest.vision_items TO fq_app;
CREATE POLICY dev_own ON fitquest.vision_items TO fq_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles));
GRANT SELECT, INSERT, UPDATE ON fitquest.ingredients,fitquest.inventory_items,fitquest.recipes,
    fitquest.recipe_ingredients,fitquest.planned_meals,fitquest.meal_entries,fitquest.nutrition_targets,
    fitquest.goal_groups,fitquest.goals,fitquest.goal_entries,fitquest.goal_steps,
    fitquest.goal_challenges TO fq_app;
GRANT SELECT ON fitquest.meal_slots TO fq_app;
GRANT DELETE ON fitquest.recipe_ingredients,fitquest.goal_challenges TO fq_app;
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['ingredients','inventory_items','recipes','recipe_ingredients',
        'meal_slots','planned_meals','meal_entries','nutrition_targets','goal_groups','goals',
        'goal_entries','goal_steps','goal_challenges'] LOOP
        EXECUTE format('CREATE POLICY dev_own ON fitquest.%I TO fq_app
            USING (profile_id IN (SELECT id FROM fitquest.profiles))
            WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles))',t);
    END LOOP;
END $$;
-- La función solo comparte los campos visibles, nunca mediciones individuales ni notas.
CREATE FUNCTION fitquest.dev_shared_goals()
RETURNS TABLE (owner_name text, title text, kind text, unit text, target numeric)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
    SELECT p.display_name,g.name,g.kind,g.unit,g.target FROM fitquest.goals g
    JOIN fitquest.profiles p ON g.profile_id=p.id AND p.active
    JOIN fitquest.profiles me ON me.id=nullif(current_setting('fitquest.uid',true),'')::uuid AND me.active
    WHERE g.shared AND g.state<>'archived' AND me.id<>g.profile_id
$$;
REVOKE ALL ON FUNCTION fitquest.dev_shared_goals() FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION fitquest.dev_shared_goals() TO fq_app;
ALTER TABLE fitquest.meal_entries ADD COLUMN slot_id uuid;
ALTER TABLE fitquest.meal_entries ADD FOREIGN KEY(profile_id,slot_id) REFERENCES fitquest.meal_slots;
ALTER TABLE fitquest.meal_entries ADD UNIQUE(profile_id,day,slot_id);
ALTER TABLE fitquest.meal_entries ADD COLUMN consumed boolean NOT NULL DEFAULT true;
ALTER TABLE fitquest.planned_meals ADD COLUMN cancelled boolean NOT NULL DEFAULT false;

ALTER TABLE fitquest.daily_logs ADD COLUMN details jsonb NOT NULL DEFAULT '{}';
CREATE TABLE fitquest.diary_preferences (
    profile_id uuid PRIMARY KEY REFERENCES fitquest.profiles,
    habits jsonb NOT NULL CHECK (jsonb_typeof(habits)='array')
);
ALTER TABLE fitquest.diary_preferences ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON fitquest.diary_preferences FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON fitquest.diary_preferences TO fq_app;
CREATE POLICY dev_preferences ON fitquest.diary_preferences TO fq_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles));
GRANT SELECT ON fitquest.checkpoints TO fq_app;
CREATE POLICY dev_checkpoints ON fitquest.checkpoints FOR SELECT TO fq_app
    USING (season_id IN (SELECT id FROM fitquest.seasons) AND
           (profile_id IS NULL OR profile_id IN (SELECT id FROM fitquest.profiles)));

ALTER TABLE fitquest.training_phases
    ADD COLUMN starts_on date NOT NULL,
    ADD COLUMN ends_on date NOT NULL,
    ADD COLUMN archived boolean NOT NULL DEFAULT false,
    ADD CHECK (starts_on <= ends_on);
ALTER TABLE fitquest.planned_sessions DROP CONSTRAINT planned_sessions_status_check,
    ADD CONSTRAINT planned_sessions_status_check CHECK
        (status IN ('planned','skipped','rescheduled','completed','replaced','removed'));
GRANT SELECT, INSERT ON fitquest.training_plans TO fq_app;
GRANT SELECT, INSERT, UPDATE ON fitquest.training_phases TO fq_app;
CREATE POLICY dev_training ON fitquest.training_plans TO fq_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles));
CREATE POLICY dev_training ON fitquest.training_phases TO fq_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles));

GRANT SELECT ON fitquest.hard75_settings TO fq_app;
CREATE POLICY dev_read_hard75 ON fitquest.hard75_settings FOR SELECT TO fq_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles WHERE active));

CREATE TABLE fitquest.winner_reviews (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transaction_id xid8 NOT NULL DEFAULT pg_current_xact_id(),
    season_ids uuid[] NOT NULL,
    kind text NOT NULL CHECK (kind IN ('week','period','season')),
    label text NOT NULL,
    starts_on date NOT NULL,
    ends_on date NOT NULL,
    previous_id uuid NOT NULL,
    previous_name text NOT NULL,
    current_name text,
    changed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (transaction_id, kind, starts_on, ends_on, season_ids)
);
ALTER TABLE fitquest.winner_reviews ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON fitquest.winner_reviews FROM PUBLIC,anon,authenticated,fq_app;
GRANT SELECT(id,kind,label,starts_on,ends_on,previous_name,current_name,changed_at)
    ON fitquest.winner_reviews TO fq_app;
CREATE POLICY dev_shared_reviews ON fitquest.winner_reviews FOR SELECT TO fq_app
    USING (current_name IS NOT NULL AND season_ids <@ ARRAY(
        SELECT season_id FROM fitquest.season_participants));

-- Mismo libro y orden que dev_standings/dev_weekly, sin materializar otro saldo.
CREATE FUNCTION fitquest.review_leader(ids uuid[], first_day date, last_day date)
RETURNS TABLE (winner uuid, alias text)
LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog AS $$
    SELECT p.id,p.display_name
    FROM fitquest.season_participants sp JOIN fitquest.profiles p ON p.id=sp.profile_id
    LEFT JOIN fitquest.point_events e ON e.profile_id=p.id AND e.season_id=sp.season_id
        AND e.day BETWEEN first_day AND last_day
    WHERE sp.season_id=ANY(ids) AND p.active
    GROUP BY p.id,p.display_name
    ORDER BY coalesce(sum(e.points),0) DESC,p.display_name,p.id LIMIT 1
$$;

-- La primera escritura conserva el estado previo de cada intervalo ya terminado.
CREATE FUNCTION fitquest.capture_closed_leaders() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE
    effective date;
    today_local date := (now() AT TIME ZONE 'America/Mexico_City')::date;
    monday date;
    days date[];
    win record;
BEGIN
    IF TG_OP='UPDATE' AND (OLD.profile_id,OLD.day,OLD.points,OLD.season_id)
        IS NOT DISTINCT FROM (NEW.profile_id,NEW.day,NEW.points,NEW.season_id) THEN RETURN NEW; END IF;
    days := CASE TG_OP WHEN 'INSERT' THEN ARRAY[NEW.day] WHEN 'DELETE' THEN ARRAY[OLD.day]
                       ELSE ARRAY[OLD.day,NEW.day] END;
    FOR effective IN SELECT DISTINCT unnest(days) LOOP
        monday := date_trunc('week',effective)::date;
        IF monday+6 >= today_local AND NOT EXISTS (
            SELECT FROM fitquest.competition_periods WHERE effective BETWEEN starts_on AND ends_on AND ends_on<today_local
            UNION ALL SELECT FROM fitquest.seasons WHERE effective BETWEEN starts_on AND ends_on AND ends_on<today_local
        ) THEN CONTINUE; END IF;
        PERFORM pg_advisory_xact_lock(273042);
        FOR win IN
            SELECT 'period' AS kind,label,starts_on,ends_on,ARRAY[season_id] AS ids
            FROM fitquest.competition_periods
            WHERE effective BETWEEN starts_on AND ends_on AND ends_on<today_local
            UNION ALL
            SELECT 'season',name,starts_on,ends_on,ARRAY[id] FROM fitquest.seasons
            WHERE effective BETWEEN starts_on AND ends_on AND ends_on<today_local
            UNION ALL
            SELECT 'week','Semana',monday,monday+6,array_agg(id ORDER BY id)
            FROM fitquest.seasons WHERE starts_on<=monday+6 AND ends_on>=monday
            HAVING monday+6<today_local AND count(*)>0
        LOOP
            INSERT INTO fitquest.winner_reviews(season_ids,kind,label,starts_on,ends_on,previous_id,previous_name)
            SELECT win.ids,win.kind,win.label,win.starts_on,win.ends_on,winner,alias
            FROM fitquest.review_leader(win.ids,win.starts_on,win.ends_on)
            ON CONFLICT DO NOTHING;
        END LOOP;
    END LOOP;
    IF TG_OP='DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $$;

-- Solo publicar cambios netos tras guardar todas las filas de una operación.
CREATE FUNCTION fitquest.finish_leader_review() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE leader record;
BEGIN
    SELECT * INTO leader FROM fitquest.review_leader(NEW.season_ids,NEW.starts_on,NEW.ends_on);
    IF leader.winner IS NULL OR leader.winner=NEW.previous_id THEN
        DELETE FROM fitquest.winner_reviews WHERE id=NEW.id;
    ELSE
        UPDATE fitquest.winner_reviews SET current_name=leader.alias WHERE id=NEW.id;
    END IF;
    RETURN NULL;
END $$;
REVOKE ALL ON FUNCTION fitquest.review_leader(uuid[],date,date),fitquest.capture_closed_leaders(),
    fitquest.finish_leader_review() FROM PUBLIC,anon,authenticated,fq_app;
CREATE TRIGGER capture_closed_leaders BEFORE INSERT OR UPDATE OR DELETE ON fitquest.point_events
    FOR EACH ROW EXECUTE FUNCTION fitquest.capture_closed_leaders();
CREATE CONSTRAINT TRIGGER finish_leader_review AFTER INSERT ON fitquest.winner_reviews
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION fitquest.finish_leader_review();

CREATE TABLE fitquest.discord_codes (
    discord_id text PRIMARY KEY,
    digest text UNIQUE NOT NULL,
    expires_at timestamptz NOT NULL
);
CREATE TABLE fitquest.discord_runs (
    event_key text PRIMARY KEY,
    reserved_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz
);
ALTER TABLE fitquest.discord_codes ENABLE ROW LEVEL SECURITY;
ALTER TABLE fitquest.discord_runs ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON fitquest.discord_codes, fitquest.discord_runs FROM PUBLIC, anon, authenticated, fq_app;
INSERT INTO fitquest.activities(code,name,icon) VALUES ('libre','Ejercicio libre','dumbbell')
    ON CONFLICT DO NOTHING;

-- La web solo puede canjear un resumen, consultar su estado y retirar el consentimiento.
CREATE FUNCTION fitquest.discord_settings(op text, ticket text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE
    uid uuid := nullif(current_setting('fitquest.uid',true),'')::uuid;
    recipient text;
BEGIN
    PERFORM 1 FROM fitquest.profiles WHERE id=uid AND active FOR UPDATE;
    IF NOT FOUND THEN RETURN NULL; END IF;
    IF op='link' THEN
        DELETE FROM fitquest.discord_codes WHERE digest=ticket AND expires_at>clock_timestamp()
            RETURNING discord_id INTO recipient;
        IF NOT FOUND THEN RETURN NULL; END IF;
        INSERT INTO fitquest.discord_connections(profile_id,discord_id) VALUES(uid,recipient)
            ON CONFLICT DO NOTHING;
        IF NOT FOUND THEN RETURN NULL; END IF;
    ELSIF op='unlink' THEN
        DELETE FROM fitquest.discord_connections WHERE profile_id=uid;
    ELSIF op='enable' THEN
        PERFORM 1 FROM fitquest.discord_connections WHERE profile_id=uid;
        IF NOT FOUND THEN RETURN NULL; END IF;
    ELSIF op NOT IN ('disable','status') THEN
        RETURN NULL;
    END IF;
    IF op<>'status' THEN
        UPDATE fitquest.profiles SET notifications=notifications || jsonb_build_object('discord',op='enable')
            WHERE id=uid;
    END IF;
    RETURN jsonb_build_object('linked',EXISTS(SELECT FROM fitquest.discord_connections WHERE profile_id=uid),
        'enabled',coalesce((SELECT notifications->'discord' FROM fitquest.profiles WHERE id=uid),'false'::jsonb));
END $$;
REVOKE ALL ON FUNCTION fitquest.discord_settings(text,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION fitquest.discord_settings(text,text) TO fq_app;
-- Sin LOGIN hasta que la administradora configure el proceso aislado.
CREATE ROLE fq_discord NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
GRANT USAGE ON SCHEMA fitquest TO fq_discord;
GRANT SELECT ON fitquest.competition_totals TO fq_discord;
DO $permissions$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['profiles','discord_connections','discord_codes','discord_runs',
        'notification_deliveries','planned_sessions','activities','planned_meals','meal_slots',
        'recipes','meal_entries','diary_preferences','season_participants','seasons','competition_periods',
        'point_events','reward_catalog','reward_assignments','challenges','challenge_instances',
        'bingo_cells','bingo_boards'] LOOP
        EXECUTE format('CREATE POLICY worker_read ON fitquest.%I FOR SELECT TO fq_discord USING (true)',t);
        EXECUTE format('GRANT SELECT ON fitquest.%I TO fq_discord',t);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['discord_codes','discord_runs','notification_deliveries','reward_assignments',
        'challenges','challenge_instances','bingo_cells','bingo_boards'] LOOP
        EXECUTE format('CREATE POLICY worker_insert ON fitquest.%I FOR INSERT TO fq_discord WITH CHECK (true)',t);
        EXECUTE format('GRANT INSERT ON fitquest.%I TO fq_discord',t);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['discord_codes','discord_runs','notification_deliveries','seasons',
                              'discord_connections'] LOOP
        EXECUTE format('CREATE POLICY worker_edit ON fitquest.%I FOR UPDATE TO fq_discord USING (true)',t);
    END LOOP;
END $permissions$;
CREATE POLICY worker_expire ON fitquest.discord_codes FOR DELETE TO fq_discord USING (true);
GRANT DELETE,UPDATE ON fitquest.discord_codes TO fq_discord;
GRANT UPDATE(finished_at) ON fitquest.discord_runs TO fq_discord;
GRANT UPDATE(delivered_at) ON fitquest.notification_deliveries TO fq_discord;
GRANT UPDATE(status) ON fitquest.seasons TO fq_discord;
GRANT UPDATE(linked_at) ON fitquest.discord_connections TO fq_discord;
CREATE FUNCTION fitquest.missing_count(d date) RETURNS bigint
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
    SELECT count(*) FROM fitquest.profiles p WHERE active
    AND NOT EXISTS (SELECT FROM fitquest.habit_entries h WHERE h.profile_id=p.id AND h.day=d)
    AND NOT EXISTS (SELECT FROM fitquest.health_measurements h WHERE h.profile_id=p.id AND h.day=d)
    AND NOT EXISTS (SELECT FROM fitquest.daily_logs l WHERE l.profile_id=p.id AND l.day=d AND l.details<>'{}'::jsonb)
$$;
REVOKE ALL ON FUNCTION fitquest.missing_count(date) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION fitquest.missing_count(date) TO fq_discord;
REVOKE INSERT ON fitquest.reward_assignments FROM fq_app;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA fitquest FROM PUBLIC,anon,authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA fitquest FROM PUBLIC,anon,authenticated;

-- Categorías originales de Plan que no tienen una disciplina más específica.
INSERT INTO fitquest.activities(code,name,icon) VALUES
 ('cardio','Cardio','heart'),('descanso','Descanso','moon');

-- Evidencia de transición sin acceso desde web, Discord ni la API pública.
CREATE TABLE fitquest.legacy_archive (
    source text NOT NULL,
    source_key text NOT NULL,
    profile_id uuid REFERENCES fitquest.profiles,
    payload jsonb NOT NULL,
    PRIMARY KEY (source,source_key)
);
ALTER TABLE fitquest.legacy_archive ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON fitquest.legacy_archive FROM PUBLIC,anon,authenticated,fq_app,fq_discord;
