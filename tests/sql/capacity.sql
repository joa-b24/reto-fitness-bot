-- Solo para el clúster de check_sql.py. No carga información externa.
BEGIN;
SET LOCAL search_path = fitquest, pg_catalog;
CREATE TEMP VIEW footprint AS
SELECT sum(pg_total_relation_size(oid)) AS bytes
FROM pg_class WHERE relnamespace = 'fitquest'::regnamespace AND relkind = 'r';
CREATE TEMP TABLE baseline AS SELECT * FROM footprint;

INSERT INTO profiles(id, display_name) SELECT id, 'Demo' FROM auth.users ORDER BY id LIMIT 3;
INSERT INTO seasons(name, starts_on, ends_on)
VALUES ('Demo', current_date - 366, current_date - 2);
INSERT INTO season_participants SELECT s.id,p.id,s.starts_on FROM seasons s CROSS JOIN profiles p;
INSERT INTO daily_logs(profile_id,day)
SELECT id, current_date-i FROM profiles CROSS JOIN generate_series(2,366) i;
INSERT INTO habits(code,label,category)
SELECT 'demo-'||i,'Demo','test' FROM generate_series(1,20) i;
INSERT INTO habit_entries(profile_id,day,habit,value,met)
SELECT profile_id,day,code,'1',true FROM daily_logs CROSS JOIN habits;
INSERT INTO point_events(season_id,profile_id,day,origin_type,origin_key,rule_key,points)
SELECT s.id,h.profile_id,h.day,'habit',h.id::text,h.habit,1
FROM habit_entries h CROSS JOIN seasons s;
INSERT INTO activities(code,name,icon) VALUES ('demo','Demo','demo');
INSERT INTO planned_sessions(profile_id,day,activity)
SELECT profile_id,day,'demo' FROM daily_logs;
INSERT INTO workout_sessions(profile_id,day,planned_id,activity,minutes)
SELECT profile_id,day,id,activity,30 FROM planned_sessions;
INSERT INTO meal_slots(profile_id,label,scheduled_time)
SELECT id,'Demo '||i,make_time(i,0,0) FROM profiles CROSS JOIN generate_series(1,6) i;
INSERT INTO recipes(profile_id,name,category) SELECT id,'Demo','Demo' FROM profiles;
INSERT INTO planned_meals(profile_id,day,slot_id,recipe_id)
SELECT d.profile_id,d.day,m.id,r.id FROM daily_logs d
JOIN meal_slots m USING(profile_id) JOIN recipes r USING(profile_id);
INSERT INTO meal_entries(profile_id,day,planned_id,recipe_id,snapshot)
SELECT profile_id,day,id,recipe_id,jsonb_build_object('demo',repeat('x',800)) FROM planned_meals;
INSERT INTO notification_deliveries(profile_id,event_key,scheduled_at)
SELECT profile_id,day::text||'-'||i,day FROM daily_logs CROSS JOIN generate_series(1,8) i;
INSERT INTO entry_revisions(profile_id,entity,record_key,previous_value)
SELECT profile_id,'demo',day::text,'{"value":1}' FROM daily_logs;
SELECT f.bytes AS total_bytes, f.bytes-b.bytes AS added_bytes FROM footprint f, baseline b;
CREATE TEMP TABLE before_photos AS SELECT * FROM footprint;
INSERT INTO progress_photos(profile_id,day,object_ref,kind)
SELECT profile_id,day,profile_id::text||'/'||day::text||'.webp','demo' FROM daily_logs;
SELECT f.bytes-b.bytes AS photo_metadata_bytes FROM footprint f, before_photos b;
ROLLBACK;
