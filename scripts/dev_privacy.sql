-- Solo fitquest-dev. Ejecutar el bloque completo en SQL Editor como postgres.
DO $test$
DECLARE
    ids uuid[];
    account uuid;
BEGIN
    SELECT array_agg(p.id ORDER BY u.email) INTO ids
    FROM fitquest.profiles p JOIN auth.users u ON u.id=p.id
    WHERE p.active AND (lower(u.email), p.role, p.display_name) IN (
        ('admin@fitquest.example','admin','Admin Demo'),
        ('demo1@fitquest.example','participant','Demo 1'),
        ('demo2@fitquest.example','participant','Demo 2'),
        ('demo3@fitquest.example','participant','Demo 3'));
    IF cardinality(ids) IS DISTINCT FROM 4 OR (SELECT count(*) FROM auth.users) <> 4
       OR (SELECT count(*) FROM fitquest.profiles) <> 4
       OR EXISTS (SELECT FROM fitquest.daily_logs) OR EXISTS (SELECT FROM fitquest.goals) THEN
        RAISE EXCEPTION 'Se requiere fitquest-dev con cuatro perfiles demo y sin registros ni metas';
    END IF;
    IF has_schema_privilege('anon','fitquest','USAGE') THEN
        RAISE EXCEPTION 'Acceso anónimo inesperado';
    END IF;
    -- La excepción de control revierte toda la subtransacción. Los errores reales se propagan.
    BEGIN
        -- Usar el mismo día local que check_day(), incluso si el servidor ya cambió de fecha.
        INSERT INTO fitquest.daily_logs(profile_id,day)
            SELECT id,(CURRENT_TIMESTAMP AT TIME ZONE timezone)::date FROM fitquest.profiles;
        INSERT INTO fitquest.health_measurements(profile_id,day,metric,value,unit)
            SELECT profile_id,day,'demo',1,'u' FROM fitquest.daily_logs;
        INSERT INTO fitquest.goals(profile_id,name,kind,target,starts_on,shared)
            SELECT profile_id,'Demo','cumulative',5,day,profile_id=ids[2] FROM fitquest.daily_logs;
        FOREACH account IN ARRAY ids LOOP
            PERFORM set_config('request.jwt.claim.sub',account::text,true);
            PERFORM set_config('request.jwt.claims',
                jsonb_build_object('sub',account,'role','authenticated')::text,true);
            SET LOCAL ROLE authenticated;
            IF current_user <> 'authenticated' OR auth.uid() IS DISTINCT FROM account
               OR (SELECT count(*) FROM fitquest.profiles) <> 1
               OR NOT EXISTS (SELECT FROM fitquest.profiles WHERE id=account)
               OR (SELECT count(*) FROM fitquest.health_measurements) <> 1
               OR NOT EXISTS (SELECT FROM fitquest.health_measurements WHERE profile_id=account)
               OR (SELECT count(*) FROM fitquest.goals) <> (CASE WHEN account=ids[2] THEN 1 ELSE 2 END)
               OR NOT EXISTS (SELECT FROM fitquest.goals WHERE profile_id=account)
               OR NOT EXISTS (SELECT FROM fitquest.goals WHERE profile_id=ids[2] AND shared)
               OR has_table_privilege('fitquest.profiles','UPDATE')
               OR has_table_privilege('fitquest.point_events','INSERT') THEN
                RAISE EXCEPTION 'Falló el aislamiento del perfil de prueba %',array_position(ids,account);
            END IF;
            RESET ROLE;
        END LOOP;
        RAISE SQLSTATE 'ZX001' USING MESSAGE = 'Revertir ensayo';
    EXCEPTION WHEN SQLSTATE 'ZX001' THEN NULL;
    END;
    IF EXISTS (SELECT FROM fitquest.daily_logs) OR EXISTS (SELECT FROM fitquest.goals) THEN
        RAISE EXCEPTION 'No se revirtió el ensayo';
    END IF;
END $test$;
