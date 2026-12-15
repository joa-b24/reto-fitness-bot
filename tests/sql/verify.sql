SET search_path = fitquest, pg_catalog;
SET plpgsql.check_asserts = on;
DO $$
BEGIN
    ASSERT (SELECT count(*) FROM profiles) = 4;
    ASSERT (SELECT count(*) FROM profiles WHERE role = 'admin') = 1;
    ASSERT EXISTS (SELECT FROM profiles WHERE id = md5('1')::uuid AND role = 'admin'
                   AND display_name = 'Admin Demo');
END $$;
INSERT INTO seasons(id, name, starts_on, ends_on)
VALUES (md5('season')::uuid, 'Demo', '2027-01-01', '2027-12-31');
INSERT INTO season_participants SELECT s.id, p.id, s.starts_on FROM profiles p CROSS JOIN seasons s;
INSERT INTO competition_periods (season_id, position, label, starts_on, ends_on)
SELECT s.id, i, 'B' || i, make_date(2027,2*i-1,1),
       (make_date(2027,2*i-1,1) + interval '2 months')::date - 1
FROM seasons s CROSS JOIN generate_series(1,6) i;
UPDATE seasons SET status = 'active';
SET CONSTRAINTS ALL IMMEDIATE;

DO $$
DECLARE
    a uuid := md5('1')::uuid;
    b uuid := md5('2')::uuid;
    d date := current_date - 10;
    item uuid;
    recipe uuid;
    y integer := extract(year FROM current_date)::int - 2;
    season uuid := md5('past')::uuid;
BEGIN
    ASSERT (SELECT sum(ends_on-starts_on+1) FROM competition_periods) = 365;
    BEGIN
        UPDATE competition_periods SET starts_on = starts_on-1 WHERE position = 2;
        RAISE EXCEPTION 'Se aceptó solapamiento';
    EXCEPTION WHEN exclusion_violation THEN NULL;
    END;
    BEGIN
        DELETE FROM competition_periods WHERE position = 2;
        RAISE EXCEPTION 'Se aceptó un hueco';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        INSERT INTO daily_logs(profile_id,day) VALUES(a,current_date+2);
        RAISE EXCEPTION 'Se aceptó un registro futuro';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    INSERT INTO daily_logs(profile_id,day) SELECT id,d FROM profiles;
    INSERT INTO habits VALUES ('demo','Demo','test','u');
    INSERT INTO habit_targets(profile_id,habit,validity,direction,target,points)
        VALUES(a,'demo',daterange(d,d+2),'+',10,8);
    BEGIN
        INSERT INTO habit_targets(profile_id,habit,validity,direction,target,points)
            VALUES(a,'demo',daterange(d+1,d+3),'+',20,8);
        RAISE EXCEPTION 'Vigencias superpuestas';
    EXCEPTION WHEN exclusion_violation THEN NULL;
    END;
    INSERT INTO activities(code,name,icon) VALUES ('demo','Demo','demo');
    INSERT INTO planned_sessions(profile_id,activity,day)
        VALUES (a,'demo',current_date+10),(a,'demo',current_date+10);
    FOR attempt IN 1..2 LOOP
        INSERT INTO migration_records(source,source_key,destination,record_key,fingerprint)
            VALUES ('fixture','item','habit_entries','demo','v1') ON CONFLICT DO NOTHING;
        INSERT INTO habit_entries(profile_id,day,habit,value,met)
            VALUES (a,d,'demo','0',false) ON CONFLICT DO NOTHING;
    END LOOP;
    ASSERT (SELECT count(*) FROM migration_records)=1;
    ASSERT (SELECT count(*) FROM habit_entries WHERE value='0'::jsonb AND NOT met)=1;
    INSERT INTO health_measurements SELECT id,d,'demo',1,'u' FROM profiles;
    INSERT INTO progress_photos(profile_id,day,object_ref,kind)
        SELECT id,d,'synthetic','test' FROM profiles;
    INSERT INTO ingredients(profile_id,name,category,unit,energy,protein,carbs,fat)
        VALUES (a,'Demo','Demo','unidad',1,1,1,1) RETURNING id INTO item;
    INSERT INTO recipes(profile_id,name,category) VALUES (b,'Demo','Demo') RETURNING id INTO recipe;
    BEGIN
        INSERT INTO recipe_ingredients VALUES (b,recipe,item,0.5);
        RAISE EXCEPTION 'Se mezclaron propietarias';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
    INSERT INTO goals(profile_id,name,kind,target,starts_on) SELECT id,'Demo','cumulative',5,d FROM profiles;
    INSERT INTO goal_entries(profile_id,goal_id,day,value) SELECT profile_id,id,d,1 FROM goals;
    ASSERT NOT EXISTS (SELECT FROM point_events);
    UPDATE goals SET shared = true WHERE profile_id = b;

    -- Año pasado para probar puntos completos sin insertar hechos futuros.
    INSERT INTO seasons VALUES (season,'Test',make_date(y,1,1),make_date(y,12,31),'draft');
    INSERT INTO season_participants SELECT season,id,make_date(y,1,1) FROM profiles;
    INSERT INTO competition_periods(season_id,position,label,starts_on,ends_on)
        SELECT season,i,'B'||i,make_date(y,2*i-1,1),
               (make_date(y,2*i-1,1)+interval '2 months')::date-1 FROM generate_series(1,6) i;
    UPDATE seasons SET status='active' WHERE id=season;
    INSERT INTO daily_logs(profile_id,day)
        SELECT a,starts_on FROM competition_periods WHERE season_id=season
        UNION SELECT a,ends_on FROM competition_periods WHERE season_id=season;
    FOR attempt IN 1..2 LOOP
        INSERT INTO point_events(season_id,profile_id,day,origin_type,origin_key,rule_key,points)
            SELECT season,a,day,'fixture',day::text,'demo',CASE WHEN extract(day FROM day)=1 THEN 8 ELSE -2 END
            FROM daily_logs WHERE profile_id=a AND extract(year FROM day)=y
            ON CONFLICT (profile_id,origin_type,origin_key,rule_key) DO NOTHING;
    END LOOP;
    ASSERT (SELECT count(*) FROM point_events)=12;
    ASSERT (SELECT points FROM competition_totals WHERE season_id=season AND profile_id=a AND period_id IS NULL)=36;
    ASSERT (SELECT count(*) FROM competition_totals WHERE season_id=season AND profile_id=a AND period_id IS NOT NULL AND points=6)=6;
    ASSERT (SELECT points FROM competition_totals WHERE season_id=season AND profile_id=b AND period_id IS NULL)=0;
    BEGIN
        INSERT INTO point_events(season_id,profile_id,day,origin_type,origin_key,rule_key,points)
            VALUES (season,a,d,'demo','outside','demo',1);
        RAISE EXCEPTION 'Se aceptó movimiento fuera de temporada';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    ASSERT NOT EXISTS (SELECT FROM pg_class WHERE relnamespace='fitquest'::regnamespace
                       AND relkind='r' AND NOT relrowsecurity);
    ASSERT NOT has_schema_privilege('anon','fitquest','USAGE');
END $$;

SET ROLE authenticated;
DO $$
BEGIN
    ASSERT NOT EXISTS (SELECT FROM profiles);
    ASSERT NOT EXISTS (SELECT FROM seasons);
    FOR i IN 1..4 LOOP
        PERFORM set_config('fixture.uid',md5(i::text),true);
        ASSERT (SELECT count(*) FROM profiles)=1;
        ASSERT (SELECT count(*) FROM health_measurements)=1;
        ASSERT (SELECT count(*) FROM progress_photos)=1;
        ASSERT NOT EXISTS (SELECT FROM progress_photos WHERE profile_id<>auth.uid());
        ASSERT NOT EXISTS (SELECT FROM health_measurements WHERE profile_id<>auth.uid());
        ASSERT (SELECT count(*) FROM goals)=(CASE WHEN i=2 THEN 1 ELSE 2 END);
        ASSERT (SELECT count(*) FROM goal_entries)=1;
        ASSERT NOT has_table_privilege('fitquest.profiles','UPDATE');
        ASSERT NOT has_table_privilege('fitquest.point_events','INSERT');
        ASSERT NOT has_table_privilege('fitquest.migration_records','SELECT');
        ASSERT NOT has_table_privilege('fitquest.competition_totals','SELECT');
    END LOOP;
END $$;
RESET ROLE;
UPDATE profiles SET active=false WHERE id=md5('1')::uuid;
SET ROLE authenticated;
SELECT set_config('fixture.uid',md5('1'),false);
DO $$
BEGIN
    ASSERT NOT EXISTS (SELECT FROM goals);
    ASSERT NOT EXISTS (SELECT FROM health_measurements);
END $$;
RESET ROLE;
