-- FQ-10. Solo en laboratorio nuevo o fitquest-dev con autorización separada.
BEGIN;
DO $$
BEGIN
    IF (SELECT count(*) FROM auth.users) <> 4 OR
       (SELECT count(DISTINCT lower(email)) FROM auth.users
        WHERE lower(email) IN ('admin@fitquest.example','demo1@fitquest.example',
                               'demo2@fitquest.example','demo3@fitquest.example')) <> 4 THEN
        RAISE EXCEPTION 'Se requieren cuatro cuentas de ensayo';
    END IF;
END $$;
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
REVOKE ALL ON fitquest.discord_codes, fitquest.discord_runs FROM PUBLIC, anon, authenticated, fq_dev_app;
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
GRANT EXECUTE ON FUNCTION fitquest.discord_settings(text,text) TO fq_dev_app;
-- Sin LOGIN hasta que la administradora configure el proceso aislado.
CREATE ROLE fq_dev_discord NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
GRANT USAGE ON SCHEMA fitquest TO fq_dev_discord;
GRANT SELECT ON fitquest.competition_totals TO fq_dev_discord;
DO $permissions$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['profiles','discord_connections','discord_codes','discord_runs',
        'notification_deliveries','planned_sessions','activities','planned_meals','meal_slots',
        'recipes','meal_entries','diary_preferences','season_participants','seasons','competition_periods',
        'point_events','reward_catalog','reward_assignments','challenges','challenge_instances',
        'bingo_cells','bingo_boards'] LOOP
        EXECUTE format('CREATE POLICY worker_read ON fitquest.%I FOR SELECT TO fq_dev_discord USING (true)',t);
        EXECUTE format('GRANT SELECT ON fitquest.%I TO fq_dev_discord',t);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['discord_codes','discord_runs','notification_deliveries','reward_assignments',
        'challenges','challenge_instances','bingo_cells','bingo_boards'] LOOP
        EXECUTE format('CREATE POLICY worker_insert ON fitquest.%I FOR INSERT TO fq_dev_discord WITH CHECK (true)',t);
        EXECUTE format('GRANT INSERT ON fitquest.%I TO fq_dev_discord',t);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['discord_codes','discord_runs','notification_deliveries','seasons',
                              'discord_connections'] LOOP
        EXECUTE format('CREATE POLICY worker_edit ON fitquest.%I FOR UPDATE TO fq_dev_discord USING (true)',t);
    END LOOP;
END $permissions$;
CREATE POLICY worker_expire ON fitquest.discord_codes FOR DELETE TO fq_dev_discord USING (true);
GRANT DELETE,UPDATE ON fitquest.discord_codes TO fq_dev_discord;
GRANT UPDATE(finished_at) ON fitquest.discord_runs TO fq_dev_discord;
GRANT UPDATE(delivered_at) ON fitquest.notification_deliveries TO fq_dev_discord;
GRANT UPDATE(status) ON fitquest.seasons TO fq_dev_discord;
GRANT UPDATE(linked_at) ON fitquest.discord_connections TO fq_dev_discord;
CREATE FUNCTION fitquest.missing_count(d date) RETURNS bigint
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
    SELECT count(*) FROM fitquest.profiles p WHERE active
    AND NOT EXISTS (SELECT FROM fitquest.habit_entries h WHERE h.profile_id=p.id AND h.day=d)
    AND NOT EXISTS (SELECT FROM fitquest.health_measurements h WHERE h.profile_id=p.id AND h.day=d)
    AND NOT EXISTS (SELECT FROM fitquest.daily_logs l WHERE l.profile_id=p.id AND l.day=d AND l.details<>'{}'::jsonb)
$$;
REVOKE ALL ON FUNCTION fitquest.missing_count(date) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION fitquest.missing_count(date) TO fq_dev_discord;
COMMIT;
