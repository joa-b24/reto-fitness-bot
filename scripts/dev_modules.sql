-- Solo se instala en el laboratorio PostgreSQL local después de dev_features.sql.
BEGIN;
GRANT SELECT,INSERT ON fitquest.vision_items TO fq_dev_app;
CREATE POLICY dev_own ON fitquest.vision_items TO fq_dev_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles));
GRANT SELECT, INSERT, UPDATE ON fitquest.ingredients,fitquest.inventory_items,fitquest.recipes,
    fitquest.recipe_ingredients,fitquest.planned_meals,fitquest.meal_entries,fitquest.nutrition_targets,
    fitquest.goal_groups,fitquest.goals,fitquest.goal_entries,fitquest.goal_steps,
    fitquest.goal_challenges TO fq_dev_app;
GRANT SELECT ON fitquest.meal_slots TO fq_dev_app;
GRANT DELETE ON fitquest.recipe_ingredients,fitquest.goal_challenges TO fq_dev_app;
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['ingredients','inventory_items','recipes','recipe_ingredients',
        'meal_slots','planned_meals','meal_entries','nutrition_targets','goal_groups','goals',
        'goal_entries','goal_steps','goal_challenges'] LOOP
        EXECUTE format('CREATE POLICY dev_own ON fitquest.%I TO fq_dev_app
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
GRANT EXECUTE ON FUNCTION fitquest.dev_shared_goals() TO fq_dev_app;
ALTER TABLE fitquest.meal_entries ADD COLUMN slot_id uuid;
ALTER TABLE fitquest.meal_entries ADD FOREIGN KEY(profile_id,slot_id) REFERENCES fitquest.meal_slots;
ALTER TABLE fitquest.meal_entries ADD UNIQUE(profile_id,day,slot_id);
ALTER TABLE fitquest.meal_entries ADD COLUMN consumed boolean NOT NULL DEFAULT true;
ALTER TABLE fitquest.planned_meals ADD COLUMN cancelled boolean NOT NULL DEFAULT false;
INSERT INTO fitquest.meal_slots(profile_id,label,scheduled_time)
SELECT p.id,t.label,t.hour::time FROM fitquest.profiles p CROSS JOIN (VALUES
    ('Pre-entreno 1','05:30'),('Post-entreno','08:00'),('Almuerzo','11:00'),
    ('Comida','14:00'),('Pre-entreno 2','16:30'),('Cena','20:00')) t(label,hour);
INSERT INTO fitquest.nutrition_targets(profile_id,validity,energy,protein,carbs,fat)
SELECT id,'(,)'::daterange,'[1800,2100]','[90,120]','[180,250]','[50,75]' FROM fitquest.profiles;
INSERT INTO fitquest.challenges(code,kind,title,description,points) VALUES
    ('demo-mini','mini','Mini de ensayo','Prueba de registro diario',5),
    ('demo-week','weekly','Semanal de ensayo','Prueba de cumplimiento semanal',10),
    ('demo-bingo','bingo','Bingo de ensayo','Código ficticio para probar el bingo: DEMO',20);
INSERT INTO fitquest.challenge_instances(season_id,challenge_code,starts_at,ends_at,points,source_key)
SELECT s.id,c.code,greatest(d::date,s.starts_on)::timestamp AT TIME ZONE 'America/Mexico_City',
    (least(s.ends_on+1,d::date+freq.days)::timestamp AT TIME ZONE 'America/Mexico_City')-interval '1 microsecond',
    c.points,'fixture-'||s.name||'-'||c.code||'-'||d::date
FROM fitquest.seasons s CROSS JOIN fitquest.challenges c
CROSS JOIN LATERAL (SELECT CASE WHEN c.kind='mini' THEN 1 ELSE 7 END AS days) freq
CROSS JOIN LATERAL generate_series(CASE WHEN c.kind='mini' THEN s.starts_on::timestamp
    ELSE date_trunc('week',s.starts_on::timestamp) END,s.ends_on::timestamp,make_interval(days=>freq.days)) d
WHERE c.code LIKE 'demo-%';
INSERT INTO fitquest.bingo_boards SELECT id,'DEMO' FROM fitquest.challenge_instances WHERE challenge_code='demo-bingo';
INSERT INTO fitquest.achievements VALUES
    ('demo-first','Ensayo de logro','{"tipo":"habitos","valor":1}',0);
COMMIT;
