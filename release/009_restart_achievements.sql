-- Solo en el destino migrado y con el reinicio de ambas participantes aprobado.
-- El archivo no es accesible desde la aplicación. No se tocan los movimientos.
LOCK TABLE fitquest.user_achievements IN SHARE ROW EXCLUSIVE MODE;
LOCK TABLE fitquest.point_events IN SHARE MODE;
CREATE TEMP TABLE prior_totals ON COMMIT DROP AS
    SELECT profile_id,count(*) AS n,sum(points) AS total FROM fitquest.point_events GROUP BY profile_id;
CREATE TABLE fitquest.achievement_archive (
    profile_id uuid NOT NULL, achievement_code text NOT NULL, earned_on date NOT NULL,
    archived_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(profile_id,achievement_code)
);
ALTER TABLE fitquest.achievement_archive ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON fitquest.achievement_archive FROM PUBLIC,anon,authenticated,fq_app,fq_discord;
DO $$
BEGIN
    IF (SELECT count(*) FROM fitquest.profiles)<>2 OR
       (SELECT count(*) FROM fitquest.profiles WHERE active)<>2 THEN
        RAISE EXCEPTION 'Revisar perfiles';
    END IF;
END $$;
WITH archived AS (DELETE FROM fitquest.user_achievements RETURNING profile_id,achievement_code,earned_on)
INSERT INTO fitquest.achievement_archive(profile_id,achievement_code,earned_on) SELECT * FROM archived;
UPDATE fitquest.profiles SET settings = jsonb_set(coalesce(settings,'{}'),'{achievementsFrom}',to_jsonb(now()));
-- Evitar que el proceso previo vuelva a conceder logros del historial en la transición.
CREATE FUNCTION fitquest.require_current_cycle() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
    IF current_setting('fitquest.achievement_cycle',true) IS DISTINCT FROM 'current' THEN
        RETURN NULL;
    END IF;
    RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION fitquest.require_current_cycle() FROM PUBLIC;
CREATE TRIGGER current_cycle BEFORE INSERT ON fitquest.user_achievements
    FOR EACH ROW EXECUTE FUNCTION fitquest.require_current_cycle();
DO $$
BEGIN
    IF EXISTS (SELECT FROM fitquest.user_achievements) OR
       EXISTS (SELECT FROM prior_totals p FULL JOIN
           (SELECT profile_id,count(*) AS n,sum(points) AS total FROM fitquest.point_events GROUP BY profile_id) e
           USING(profile_id) WHERE (p.n,p.total) IS DISTINCT FROM (e.n,e.total)) THEN
        RAISE EXCEPTION 'Revisar reinicio y puntos';
    END IF;
END $$;
