-- D-09 · ejecutar en una transacción, exclusivamente sobre el laboratorio ampliado.
DO $$
BEGIN
    IF (SELECT count(*) FROM auth.users) <> 4 OR
       (SELECT count(*) FROM auth.users WHERE email IN ('admin@fitquest.example','demo1@fitquest.example',
             'demo2@fitquest.example','demo3@fitquest.example')) <> 4 OR
       to_regprocedure('fitquest.dev_standings()') IS NULL OR
       to_regclass('fitquest.diary_preferences') IS NULL THEN
        RAISE EXCEPTION 'Se requiere el entorno ampliado de ensayo';
    END IF;
END $$;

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
REVOKE ALL ON fitquest.winner_reviews FROM PUBLIC,anon,authenticated,fq_dev_app;
GRANT SELECT(id,kind,label,starts_on,ends_on,previous_name,current_name,changed_at)
    ON fitquest.winner_reviews TO fq_dev_app;
CREATE POLICY dev_shared_reviews ON fitquest.winner_reviews FOR SELECT TO fq_dev_app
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
    fitquest.finish_leader_review() FROM PUBLIC,anon,authenticated,fq_dev_app;
CREATE TRIGGER capture_closed_leaders BEFORE INSERT OR UPDATE OR DELETE ON fitquest.point_events
    FOR EACH ROW EXECUTE FUNCTION fitquest.capture_closed_leaders();
CREATE CONSTRAINT TRIGGER finish_leader_review AFTER INSERT ON fitquest.winner_reviews
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION fitquest.finish_leader_review();
