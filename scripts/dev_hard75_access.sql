-- Lectura por titular en el laboratorio ampliado. No crea ni activa intentos.
BEGIN;
DO $$
BEGIN
    IF (SELECT count(*) FROM auth.users)<>4 OR (SELECT count(*) FROM auth.users
        WHERE lower(email) IN ('admin@fitquest.example','demo1@fitquest.example',
             'demo2@fitquest.example','demo3@fitquest.example'))<>4 THEN
        RAISE EXCEPTION 'Cuentas de ensayo inesperadas';
    END IF;
END $$;
GRANT SELECT ON fitquest.hard75_settings TO fq_dev_app;
CREATE POLICY dev_read_hard75 ON fitquest.hard75_settings FOR SELECT TO fq_dev_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles WHERE active));
COMMIT;
