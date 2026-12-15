-- Aplicar el lote completo en una transacción. Requiere Auth y btree_gist.
CREATE SCHEMA fitquest;
REVOKE ALL ON SCHEMA fitquest FROM PUBLIC, anon, authenticated;
SET LOCAL search_path = fitquest, pg_catalog, extensions;

CREATE TABLE profiles (
    id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE RESTRICT,
    display_name text NOT NULL CHECK (btrim(display_name) <> ''),
    avatar_ref text,
    role text NOT NULL DEFAULT 'participant' CHECK (role IN ('admin','participant')),
    active boolean NOT NULL DEFAULT true,
    timezone text NOT NULL DEFAULT 'America/Mexico_City',
    settings jsonb NOT NULL DEFAULT '{}',
    notifications jsonb NOT NULL DEFAULT '{}',
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE discord_connections (
    profile_id uuid PRIMARY KEY REFERENCES profiles,
    discord_id text UNIQUE NOT NULL,
    linked_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE seasons (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL,
    starts_on date NOT NULL,
    ends_on date NOT NULL CHECK (ends_on >= starts_on),
    status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','active','archived'))
);

CREATE TABLE competition_periods (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    season_id uuid NOT NULL REFERENCES seasons,
    position smallint NOT NULL CHECK (position > 0),
    label text NOT NULL,
    starts_on date NOT NULL,
    ends_on date NOT NULL CHECK (ends_on >= starts_on),
    UNIQUE (season_id, position),
    EXCLUDE USING gist (season_id WITH =, daterange(starts_on, ends_on, '[]') WITH &&)
);

-- Los borradores permiten edición parcial y 2026 se puede archivar sin bimestres.
-- Al activar, exigir cobertura exacta. Validar también cambios posteriores.
CREATE FUNCTION check_calendar() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, fitquest AS $$
DECLARE
    s seasons;
    ids uuid[];
    coverage datemultirange;
BEGIN
    IF TG_TABLE_NAME = 'seasons' THEN
        ids := ARRAY[NEW.id];
    ELSE
        ids := ARRAY[OLD.season_id, NEW.season_id];
    END IF;
    FOR s IN SELECT * FROM seasons WHERE id = ANY(ids) ORDER BY id FOR UPDATE LOOP
        SELECT range_agg(daterange(starts_on, ends_on, '[]')) INTO coverage
        FROM competition_periods WHERE season_id = s.id;
        IF coverage IS NOT NULL AND NOT coverage <@ daterange(s.starts_on, s.ends_on, '[]') THEN
            RAISE EXCEPTION 'Periodo fuera de temporada' USING ERRCODE = '23514';
        END IF;
        IF (s.status = 'active' OR (coverage IS NOT NULL AND s.status = 'archived'))
           AND coverage IS DISTINCT FROM datemultirange(daterange(s.starts_on, s.ends_on, '[]')) THEN
            RAISE EXCEPTION 'Cobertura incompleta o fuera de temporada' USING ERRCODE = '23514';
        END IF;
    END LOOP;
    RETURN NULL;
END $$;

CREATE CONSTRAINT TRIGGER season_calendar AFTER INSERT OR UPDATE ON seasons
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_calendar();
CREATE CONSTRAINT TRIGGER period_calendar AFTER INSERT OR UPDATE OR DELETE ON competition_periods
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_calendar();

CREATE TABLE season_participants (
    season_id uuid REFERENCES seasons,
    profile_id uuid REFERENCES profiles,
    joined_on date NOT NULL,
    PRIMARY KEY (season_id, profile_id)
);

CREATE TABLE checkpoints (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    season_id uuid NOT NULL REFERENCES seasons,
    profile_id uuid,
    due_on date NOT NULL,
    title text NOT NULL,
    details jsonb NOT NULL DEFAULT '{}',
    FOREIGN KEY (season_id, profile_id) REFERENCES season_participants
);

CREATE TABLE daily_logs (
    profile_id uuid REFERENCES profiles,
    day date,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (profile_id, day)
);

CREATE FUNCTION check_day() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, fitquest AS $$
BEGIN
    IF NEW.day > (CURRENT_TIMESTAMP AT TIME ZONE
        (SELECT timezone FROM profiles WHERE id = NEW.profile_id))::date THEN
        RAISE EXCEPTION 'Registro futuro' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER local_day BEFORE INSERT OR UPDATE ON daily_logs
    FOR EACH ROW EXECUTE FUNCTION check_day();

CREATE TABLE habits (
    code text PRIMARY KEY,
    label text NOT NULL,
    category text NOT NULL,
    unit text
);

CREATE TABLE habit_targets (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL REFERENCES profiles,
    habit text NOT NULL REFERENCES habits,
    validity daterange NOT NULL CHECK (NOT isempty(validity)),
    direction text NOT NULL CHECK (direction IN ('+','-')),
    target numeric NOT NULL,
    points numeric NOT NULL,
    anti_target numeric,
    penalty_unit numeric CHECK (penalty_unit > 0),
    penalty_rate numeric,
    adjustment jsonb,
    EXCLUDE USING gist (profile_id WITH =, habit WITH =, validity WITH &&)
);

CREATE TABLE habit_entries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL,
    day date NOT NULL,
    habit text NOT NULL REFERENCES habits,
    value jsonb NOT NULL CHECK (jsonb_typeof(value) IN ('number','string','boolean')),
    met boolean,
    FOREIGN KEY (profile_id, day) REFERENCES daily_logs,
    UNIQUE (profile_id, day, habit)
);

CREATE TABLE health_measurements (
    profile_id uuid,
    day date,
    metric text,
    value numeric NOT NULL,
    unit text NOT NULL,
    PRIMARY KEY (profile_id, day, metric),
    FOREIGN KEY (profile_id, day) REFERENCES daily_logs
);

CREATE TABLE progress_photos (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL,
    day date NOT NULL,
    object_ref text NOT NULL,
    kind text NOT NULL,
    note text,
    FOREIGN KEY (profile_id, day) REFERENCES daily_logs
);

CREATE TABLE vision_items (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL REFERENCES profiles,
    kind text NOT NULL,
    content jsonb NOT NULL
);

CREATE TABLE entry_revisions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL REFERENCES profiles,
    entity text NOT NULL,
    record_key text NOT NULL,
    previous_value jsonb,
    recorded_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX revision_history ON entry_revisions(profile_id, entity, record_key, recorded_at);

CREATE TABLE migration_records (
    source text,
    source_key text,
    destination text,
    record_key text NOT NULL,
    fingerprint text NOT NULL,
    imported_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (source, source_key, destination)
);
