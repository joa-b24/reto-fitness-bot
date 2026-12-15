-- Exclusivo del clúster desechable. No ejecutar en Supabase.
CREATE SCHEMA extensions;
CREATE EXTENSION btree_gist WITH SCHEMA extensions;
CREATE ROLE anon;
CREATE ROLE authenticated;
CREATE SCHEMA auth;
CREATE TABLE auth.users (id uuid PRIMARY KEY, email text UNIQUE NOT NULL);
CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS
$$ SELECT coalesce(nullif(current_setting('request.jwt.claim.sub', true),''),
                   nullif(current_setting('fixture.uid', true),''))::uuid $$;
GRANT USAGE ON SCHEMA auth TO authenticated;
INSERT INTO auth.users
SELECT md5(i::text)::uuid,
       (CASE WHEN i=1 THEN 'admin' ELSE 'demo'||(i-1) END)||'@fitquest.example'
FROM generate_series(1,4) i;
