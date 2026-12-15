SET LOCAL search_path = fitquest, pg_catalog, extensions;

-- La fecha efectiva decide el periodo. No materializar clasificaciones independientes.
CREATE TABLE point_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    season_id uuid NOT NULL,
    profile_id uuid NOT NULL,
    day date NOT NULL,
    origin_type text NOT NULL,
    origin_key text NOT NULL,
    rule_key text NOT NULL,
    points numeric NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (season_id, profile_id) REFERENCES season_participants,
    FOREIGN KEY (profile_id, day) REFERENCES daily_logs,
    UNIQUE (profile_id, origin_type, origin_key, rule_key)
);
CREATE INDEX points_by_period ON point_events(season_id, day, profile_id) INCLUDE (points);

CREATE FUNCTION check_event_dates() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, fitquest AS $$
BEGIN
    IF TG_TABLE_NAME = 'seasons' THEN
        IF EXISTS (SELECT FROM point_events WHERE season_id = NEW.id
                   AND day NOT BETWEEN NEW.starts_on AND NEW.ends_on) THEN
            RAISE EXCEPTION 'La temporada excluiría puntos' USING ERRCODE = '23514';
        END IF;
    ELSE
        PERFORM FROM seasons WHERE id = NEW.season_id
            AND NEW.day BETWEEN starts_on AND ends_on FOR SHARE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'Puntos fuera de temporada' USING ERRCODE = '23514';
        END IF;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER event_dates BEFORE INSERT OR UPDATE ON point_events
    FOR EACH ROW EXECUTE FUNCTION check_event_dates();
CREATE TRIGGER preserve_event_dates BEFORE UPDATE OF starts_on, ends_on ON seasons
    FOR EACH ROW EXECUTE FUNCTION check_event_dates();

-- Solo el backend podrá leer la clasificación completa.
CREATE VIEW competition_totals WITH (security_invoker=true) AS
WITH windows AS (
    SELECT id AS season_id, NULL::uuid AS period_id, starts_on, ends_on FROM seasons
    UNION ALL
    SELECT season_id, id, starts_on, ends_on FROM competition_periods
)
SELECT w.season_id, w.period_id, p.profile_id, coalesce(sum(e.points), 0) AS points
FROM windows w JOIN season_participants p USING (season_id)
LEFT JOIN point_events e ON e.season_id = w.season_id AND e.profile_id = p.profile_id
    AND e.day BETWEEN w.starts_on AND w.ends_on
GROUP BY w.season_id, w.period_id, p.profile_id;

CREATE TABLE challenges (
    code text PRIMARY KEY,
    kind text NOT NULL,
    title text NOT NULL,
    description text,
    points numeric NOT NULL,
    settings jsonb NOT NULL DEFAULT '{}'
);
CREATE TABLE challenge_instances (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    season_id uuid NOT NULL REFERENCES seasons,
    challenge_code text NOT NULL REFERENCES challenges,
    starts_at timestamptz NOT NULL,
    ends_at timestamptz NOT NULL CHECK (ends_at >= starts_at),
    points numeric NOT NULL,
    source_key text UNIQUE
);
CREATE TABLE challenge_results (
    profile_id uuid REFERENCES profiles,
    instance_id uuid REFERENCES challenge_instances,
    completed_at timestamptz NOT NULL,
    PRIMARY KEY (profile_id, instance_id)
);
CREATE TABLE goal_challenges (
    profile_id uuid,
    goal_id uuid,
    instance_id uuid REFERENCES challenge_instances,
    PRIMARY KEY (profile_id, goal_id, instance_id),
    FOREIGN KEY (profile_id, goal_id) REFERENCES goals
);
CREATE TABLE bingo_boards (
    instance_id uuid PRIMARY KEY REFERENCES challenge_instances,
    code text NOT NULL
);
CREATE TABLE bingo_cells (
    instance_id uuid REFERENCES bingo_boards,
    position integer,
    condition jsonb NOT NULL,
    PRIMARY KEY (instance_id, position)
);
CREATE TABLE achievements (
    code text PRIMARY KEY,
    title text NOT NULL,
    rules jsonb NOT NULL,
    points numeric NOT NULL DEFAULT 0
);
CREATE TABLE user_achievements (
    profile_id uuid REFERENCES profiles,
    achievement_code text REFERENCES achievements,
    earned_on date NOT NULL,
    PRIMARY KEY (profile_id, achievement_code)
);
CREATE TABLE reward_catalog (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    kind text NOT NULL CHECK (kind IN ('reward','consequence')),
    label text NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'
);
CREATE TABLE reward_assignments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL,
    season_id uuid NOT NULL,
    reward_id uuid NOT NULL REFERENCES reward_catalog,
    assigned_on date NOT NULL,
    source_key text NOT NULL,
    UNIQUE (season_id, profile_id, source_key),
    FOREIGN KEY (season_id, profile_id) REFERENCES season_participants
);
CREATE TABLE hard75_settings (
    profile_id uuid PRIMARY KEY REFERENCES profiles,
    starts_on date NOT NULL,
    active boolean NOT NULL,
    rules jsonb NOT NULL
);
CREATE TABLE notification_deliveries (
    profile_id uuid REFERENCES profiles,
    event_key text,
    scheduled_at timestamptz NOT NULL,
    delivered_at timestamptz,
    PRIMARY KEY (profile_id, event_key)
);
