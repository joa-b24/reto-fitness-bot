-- En el panel, comprobar primero que el proyecto seleccionado sea fitquest-dev.
-- Solo metadatos. El nombre de la base por sí solo no identifica el proyecto.
SELECT current_setting('server_version') AS postgres,
       to_regnamespace('fitquest') IS NULL AS esquema_libre,
       to_regclass('auth.users') IS NOT NULL AS auth_users,
       to_regprocedure('auth.uid()') IS NOT NULL AS auth_uid,
       to_regrole('anon') IS NOT NULL AND
       to_regrole('authenticated') IS NOT NULL AS roles_ok,
       has_database_privilege(current_database(), 'CREATE') AS puede_crear_esquema,
       coalesce((SELECT n.nspname::text
                 FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace
                 WHERE e.extname = 'btree_gist'), 'no instalada') AS btree_gist;
