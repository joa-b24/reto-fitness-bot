-- Aplicar una vez sobre 007. No cambia el acceso de anon ni authenticated.
CREATE TABLE fitquest.active_training (
    profile_id uuid PRIMARY KEY REFERENCES fitquest.profiles,
    plan_id uuid NOT NULL,
    FOREIGN KEY (profile_id,plan_id) REFERENCES fitquest.training_plans
);
ALTER TABLE fitquest.active_training ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON fitquest.active_training FROM PUBLIC,anon,authenticated;
GRANT SELECT, INSERT, UPDATE ON fitquest.active_training TO fq_app;
CREATE POLICY own_training ON fitquest.active_training TO fq_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles WHERE active))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles WHERE active));

GRANT INSERT,UPDATE ON fitquest.hard75_settings TO fq_app;
CREATE POLICY own_hard75 ON fitquest.hard75_settings TO fq_app
    USING (profile_id IN (SELECT id FROM fitquest.profiles WHERE active))
    WITH CHECK (profile_id IN (SELECT id FROM fitquest.profiles WHERE active));

CREATE TABLE fitquest.publication_schedule (
    kind text PRIMARY KEY CHECK (kind IN ('mini','weekly','bingo')),
    weekday smallint CHECK (weekday BETWEEN 0 AND 6),
    at_time time NOT NULL, enabled boolean NOT NULL DEFAULT true
);
INSERT INTO fitquest.publication_schedule(kind,weekday,at_time) VALUES
 ('mini',NULL,'05:00'),('weekly',0,'05:00'),('bingo',2,'05:00');
ALTER TABLE fitquest.publication_schedule ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON fitquest.publication_schedule FROM PUBLIC,anon,authenticated;
GRANT SELECT ON fitquest.publication_schedule TO fq_discord,fq_app;
CREATE POLICY read_schedule ON fitquest.publication_schedule FOR SELECT TO fq_discord USING (true);
CREATE POLICY admin_schedule ON fitquest.publication_schedule FOR SELECT TO fq_app
    USING (EXISTS (SELECT FROM fitquest.profiles WHERE active AND role='admin'));
GRANT UPDATE(weekday,at_time,enabled) ON fitquest.publication_schedule TO fq_app;
GRANT UPDATE(title,points,rules) ON fitquest.achievements TO fq_app;
GRANT UPDATE(title,points,description) ON fitquest.challenges TO fq_app;
GRANT UPDATE(label) ON fitquest.reward_catalog TO fq_app;
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['achievements','challenges','reward_catalog','publication_schedule'] LOOP
        EXECUTE format('CREATE POLICY admin_edit ON fitquest.%I FOR UPDATE TO fq_app
            USING (EXISTS (SELECT FROM fitquest.profiles WHERE active AND role=''admin''))
            WITH CHECK (EXISTS (SELECT FROM fitquest.profiles WHERE active AND role=''admin''))',t);
    END LOOP;
END $$;
