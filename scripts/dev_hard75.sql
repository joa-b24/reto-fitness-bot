-- Historial ficticio. Solo días nuevos de demo1. Nunca modificar datos existentes.
DO $seed$
DECLARE
    uid uuid;
    d date;
BEGIN
    SELECT p.id INTO STRICT uid FROM fitquest.profiles p JOIN auth.users u ON u.id=p.id
        WHERE p.active AND u.email='demo1@fitquest.example';
    IF (SELECT count(*) FROM auth.users) <> 4 OR
       (SELECT count(*) FROM auth.users WHERE email IN ('admin@fitquest.example',
          'demo1@fitquest.example','demo2@fitquest.example','demo3@fitquest.example')) <> 4
       OR NOT EXISTS (SELECT FROM fitquest.seasons WHERE name='Archivo 2026') THEN
        RAISE EXCEPTION 'Se requiere el entorno de prueba ampliado';
    END IF;
    FOR d IN
        INSERT INTO fitquest.daily_logs(profile_id,day)
        SELECT uid, DATE '2026-12-05' + i FROM generate_series(0,7) i
        WHERE DATE '2026-12-05' + i < (now() AT TIME ZONE 'America/Mexico_City')::date
        ON CONFLICT DO NOTHING RETURNING day
    LOOP
        INSERT INTO fitquest.workout_sessions(profile_id,day,activity,minutes,rpe,outdoors)
        VALUES(uid,d,'caminar',45,3,true),(uid,d,'fuerza',50,6,false);
        INSERT INTO fitquest.habit_entries(profile_id,day,habit,value)
        SELECT uid,d,code,to_jsonb(val) FROM (VALUES
           ('sesiones',2),('sesion_exterior',1),('ejercicio',95),('rpe',6),('agua',3.9),
           ('foto',1),('calorias',1950),('proteina',105),('sin_azucar',1),('lectura',25)
        ) AS facts(code,val);
        INSERT INTO fitquest.habit_entries(profile_id,day,habit,value)
        VALUES(uid,d,'tipo_ejercicio',to_jsonb('caminar,fuerza'::text));
    END LOOP;
END $seed$;
