-- No exponer fitquest en la API de datos. Acceso de cliente de solo lectura.
SET LOCAL search_path = fitquest, pg_catalog;
REVOKE ALL ON ALL TABLES IN SCHEMA fitquest FROM PUBLIC, anon, authenticated;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA fitquest FROM PUBLIC, anon, authenticated;
GRANT USAGE ON SCHEMA fitquest TO authenticated;

DO $$
DECLARE
    t text;
BEGIN
    FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'fitquest' LOOP
        EXECUTE format('ALTER TABLE fitquest.%I ENABLE ROW LEVEL SECURITY', t);
    END LOOP;
END $$;

GRANT SELECT ON profiles TO authenticated;
CREATE POLICY own_profile ON profiles FOR SELECT TO authenticated
    USING (id = (SELECT auth.uid()) AND active);

-- Una cuenta de Auth sin perfil activo no obtiene datos. No hay excepción para admin.
DO $$
DECLARE
    t text;
    member text := 'EXISTS (SELECT FROM fitquest.profiles WHERE id = (SELECT auth.uid()))';
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'daily_logs','habit_targets','habit_entries','health_measurements','progress_photos',
        'vision_items','training_plans','training_phases','planned_sessions','workout_sessions',
        'nutrition_targets','meal_slots','ingredients','inventory_items','recipes','recipe_ingredients',
        'planned_meals','meal_entries','goal_groups','goals','goal_entries','goal_steps','goal_challenges',
        'season_participants','point_events','challenge_results','user_achievements','reward_assignments',
        'hard75_settings'
    ] LOOP
        EXECUTE format('GRANT SELECT ON fitquest.%I TO authenticated', t);
        EXECUTE format('CREATE POLICY own ON fitquest.%I FOR SELECT TO authenticated
                        USING (profile_id = (SELECT auth.uid()) AND %s)', t, member);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['seasons','competition_periods','activities','habits',
                              'challenges','challenge_instances','achievements'] LOOP
        EXECUTE format('GRANT SELECT ON fitquest.%I TO authenticated', t);
        EXECUTE format('CREATE POLICY catalog ON fitquest.%I FOR SELECT TO authenticated
                        USING (%s)', t, member);
    END LOOP;
END $$;

GRANT SELECT ON checkpoints TO authenticated;
CREATE POLICY visible_checkpoints ON checkpoints FOR SELECT TO authenticated
    USING ((profile_id IS NULL OR profile_id = (SELECT auth.uid()))
           AND EXISTS (SELECT FROM fitquest.profiles WHERE id = (SELECT auth.uid())));

-- Compartir una meta no publica notas, mediciones ni el resto de su grupo.
CREATE POLICY shared_goals ON goals FOR SELECT TO authenticated
    USING (shared AND EXISTS (SELECT FROM fitquest.profiles WHERE id = (SELECT auth.uid())));
