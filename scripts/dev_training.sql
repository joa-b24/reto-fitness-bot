-- Solo laboratorio ampliado con cuentas sinteticas, en una transacción.
DO $$
BEGIN
    IF (SELECT count(*) FROM auth.users) <> 4 OR
       (SELECT count(*) FROM auth.users WHERE email IN ('admin@fitquest.example','demo1@fitquest.example',
           'demo2@fitquest.example','demo3@fitquest.example')) <> 4 OR
       to_regclass('fitquest.diary_preferences') IS NULL OR EXISTS(SELECT FROM fitquest.training_phases)
    THEN RAISE EXCEPTION 'Se necesita el laboratorio sin fases previas';
    END IF;
END $$;

ALTER TABLE fitquest.training_phases
    ADD COLUMN starts_on date NOT NULL,
    ADD COLUMN ends_on date NOT NULL,
    ADD COLUMN archived boolean NOT NULL DEFAULT false,
    ADD CHECK (starts_on <= ends_on);
ALTER TABLE fitquest.planned_sessions DROP CONSTRAINT planned_sessions_status_check,
    ADD CONSTRAINT planned_sessions_status_check CHECK
        (status IN ('planned','skipped','rescheduled','completed','replaced','removed'));
GRANT SELECT, INSERT ON fitquest.training_plans TO fq_dev_app;
GRANT SELECT, INSERT, UPDATE ON fitquest.training_phases TO fq_dev_app;
CREATE POLICY dev_training ON fitquest.training_plans TO fq_dev_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles));
CREATE POLICY dev_training ON fitquest.training_phases TO fq_dev_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles));
