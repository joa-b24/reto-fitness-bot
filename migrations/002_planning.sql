SET LOCAL search_path = fitquest, pg_catalog, extensions;

CREATE TABLE activities (
    code text PRIMARY KEY,
    name text NOT NULL,
    icon text NOT NULL,
    color text,
    metrics jsonb NOT NULL DEFAULT '[]'
);
CREATE TABLE training_plans (
    profile_id uuid REFERENCES profiles,
    id uuid DEFAULT gen_random_uuid(),
    name text NOT NULL,
    season_id uuid REFERENCES seasons,
    PRIMARY KEY (profile_id, id)
);
CREATE TABLE training_phases (
    profile_id uuid,
    id uuid DEFAULT gen_random_uuid(),
    plan_id uuid NOT NULL,
    position integer NOT NULL,
    title text NOT NULL,
    PRIMARY KEY (profile_id, id),
    FOREIGN KEY (profile_id, plan_id) REFERENCES training_plans,
    UNIQUE (profile_id, plan_id, position)
);
CREATE TABLE planned_sessions (
    profile_id uuid NOT NULL REFERENCES profiles,
    id uuid DEFAULT gen_random_uuid(),
    phase_id uuid,
    activity text NOT NULL REFERENCES activities,
    day date NOT NULL,
    start_time time,
    minutes integer CHECK (minutes > 0),
    details jsonb NOT NULL DEFAULT '{}',
    status text NOT NULL DEFAULT 'planned' CHECK (status IN ('planned','skipped','rescheduled','completed','replaced')),
    previous_id uuid,
    PRIMARY KEY (profile_id, id),
    FOREIGN KEY (profile_id, phase_id) REFERENCES training_phases,
    FOREIGN KEY (profile_id, previous_id) REFERENCES planned_sessions
);
CREATE INDEX session_calendar ON planned_sessions(profile_id, day);
CREATE TABLE workout_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL,
    day date NOT NULL,
    planned_id uuid,
    activity text NOT NULL REFERENCES activities,
    start_time time,
    minutes integer NOT NULL CHECK (minutes > 0),
    rpe numeric CHECK (rpe BETWEEN 0 AND 10),
    outdoors boolean,
    metrics jsonb NOT NULL DEFAULT '{}',
    notes text,
    FOREIGN KEY (profile_id, day) REFERENCES daily_logs,
    FOREIGN KEY (profile_id, planned_id) REFERENCES planned_sessions,
    UNIQUE (profile_id, planned_id)
);
CREATE INDEX workout_history ON workout_sessions(profile_id, day);

CREATE TABLE nutrition_targets (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL REFERENCES profiles,
    validity daterange NOT NULL CHECK (NOT isempty(validity)),
    energy numrange,
    protein numrange,
    carbs numrange,
    fat numrange,
    water numeric CHECK (water >= 0),
    CHECK (NOT (isempty(energy) OR isempty(protein) OR isempty(carbs) OR isempty(fat))),
    EXCLUDE USING gist (profile_id WITH =, validity WITH &&)
);
CREATE TABLE meal_slots (
    profile_id uuid REFERENCES profiles,
    id uuid DEFAULT gen_random_uuid(),
    label text NOT NULL,
    scheduled_time time NOT NULL,
    PRIMARY KEY (profile_id, id)
);
CREATE TABLE ingredients (
    profile_id uuid REFERENCES profiles,
    id uuid DEFAULT gen_random_uuid(),
    name text NOT NULL,
    category text NOT NULL,
    unit text NOT NULL CHECK (unit IN ('g','ml','unidad')),
    energy numeric NOT NULL CHECK (energy >= 0),
    protein numeric NOT NULL CHECK (protein >= 0),
    carbs numeric NOT NULL CHECK (carbs >= 0),
    fat numeric NOT NULL CHECK (fat >= 0),
    archived boolean NOT NULL DEFAULT false,
    PRIMARY KEY (profile_id, id)
);
CREATE TABLE inventory_items (
    profile_id uuid,
    ingredient_id uuid,
    amount numeric NOT NULL CHECK (amount >= 0),
    PRIMARY KEY (profile_id, ingredient_id),
    FOREIGN KEY (profile_id, ingredient_id) REFERENCES ingredients
);
CREATE TABLE recipes (
    profile_id uuid REFERENCES profiles,
    id uuid DEFAULT gen_random_uuid(),
    name text NOT NULL,
    category text NOT NULL,
    archived boolean NOT NULL DEFAULT false,
    PRIMARY KEY (profile_id, id)
);
CREATE TABLE recipe_ingredients (
    profile_id uuid,
    recipe_id uuid,
    ingredient_id uuid,
    amount numeric NOT NULL CHECK (amount > 0),
    PRIMARY KEY (profile_id, recipe_id, ingredient_id),
    FOREIGN KEY (profile_id, recipe_id) REFERENCES recipes,
    FOREIGN KEY (profile_id, ingredient_id) REFERENCES ingredients
);
CREATE TABLE planned_meals (
    profile_id uuid,
    id uuid DEFAULT gen_random_uuid(),
    day date NOT NULL,
    slot_id uuid NOT NULL,
    recipe_id uuid NOT NULL,
    portions numeric NOT NULL DEFAULT 1 CHECK (portions > 0),
    PRIMARY KEY (profile_id, id),
    UNIQUE (profile_id, day, slot_id),
    FOREIGN KEY (profile_id, slot_id) REFERENCES meal_slots,
    FOREIGN KEY (profile_id, recipe_id) REFERENCES recipes
);
CREATE TABLE meal_entries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL,
    day date NOT NULL,
    planned_id uuid,
    recipe_id uuid,
    consumed_at time,
    snapshot jsonb NOT NULL CHECK (jsonb_typeof(snapshot) = 'object'),
    FOREIGN KEY (profile_id, day) REFERENCES daily_logs,
    FOREIGN KEY (profile_id, planned_id) REFERENCES planned_meals,
    FOREIGN KEY (profile_id, recipe_id) REFERENCES recipes,
    UNIQUE (profile_id, planned_id)
);
CREATE INDEX meal_history ON meal_entries(profile_id, day);

CREATE TABLE goal_groups (
    profile_id uuid REFERENCES profiles,
    id uuid DEFAULT gen_random_uuid(),
    label text NOT NULL,
    PRIMARY KEY (profile_id, id)
);
CREATE TABLE goals (
    profile_id uuid REFERENCES profiles,
    id uuid DEFAULT gen_random_uuid(),
    group_id uuid,
    name text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('ascending','descending','cumulative','steps','frequency')),
    unit text,
    initial_value numeric,
    target numeric,
    frequency_period interval,
    starts_on date NOT NULL,
    deadline date CHECK (deadline >= starts_on),
    shared boolean NOT NULL DEFAULT false,
    state text NOT NULL DEFAULT 'active' CHECK (state IN ('active','paused','completed','archived')),
    PRIMARY KEY (profile_id, id),
    FOREIGN KEY (profile_id, group_id) REFERENCES goal_groups,
    CHECK (kind = 'steps' OR target IS NOT NULL),
    CHECK (kind <> 'frequency' OR (frequency_period IS NOT NULL AND frequency_period > interval '0')),
    CHECK (kind <> 'ascending' OR (initial_value IS NOT NULL AND target > initial_value)),
    CHECK (kind <> 'descending' OR (initial_value IS NOT NULL AND target < initial_value)),
    CHECK (kind NOT IN ('frequency','cumulative') OR target > 0)
);
CREATE TABLE goal_entries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id uuid NOT NULL,
    goal_id uuid NOT NULL,
    day date NOT NULL,
    value numeric NOT NULL,
    notes text,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (profile_id, goal_id) REFERENCES goals,
    FOREIGN KEY (profile_id, day) REFERENCES daily_logs
);
CREATE INDEX goal_history ON goal_entries(profile_id, goal_id, day, recorded_at);
CREATE TABLE goal_steps (
    profile_id uuid,
    goal_id uuid,
    position integer,
    label text NOT NULL,
    completed_on date,
    PRIMARY KEY (profile_id, goal_id, position),
    FOREIGN KEY (profile_id, goal_id) REFERENCES goals,
    FOREIGN KEY (profile_id, completed_on) REFERENCES daily_logs
);
