"""Genera el lote inicial para SQL Editor. Nunca abre conexiones."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ("001_core.sql", "002_planning.sql", "003_competition.sql", "004_access.sql")

START = """-- SOLO proyecto fitquest-dev. Comprobar el nombre en el panel antes de ejecutar.
BEGIN;
DO $$
BEGIN
    IF to_regnamespace('fitquest') IS NOT NULL THEN
        RAISE EXCEPTION 'El esquema ya existe. No repetir la instalación inicial.';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace
                   WHERE e.extname='btree_gist' AND n.nspname='extensions') THEN
        RAISE EXCEPTION 'Falta btree_gist en extensions';
    END IF;
    IF to_regclass('auth.users') IS NULL OR to_regprocedure('auth.uid()') IS NULL THEN
        RAISE EXCEPTION 'Falta Supabase Auth';
    END IF;
END $$;
"""

END = """DO $$
BEGIN
    IF (SELECT count(*) FROM pg_tables WHERE schemaname='fitquest') <> 45
       OR EXISTS (SELECT FROM pg_tables WHERE schemaname='fitquest' AND NOT rowsecurity)
       OR to_regclass('fitquest.competition_totals') IS NULL
       OR has_schema_privilege('anon','fitquest','USAGE') THEN
        RAISE EXCEPTION 'Falló la verificación de estructura o permisos';
    END IF;
END $$;
COMMIT;

SELECT count(*) AS tablas,
       count(*) FILTER (WHERE rowsecurity) AS tablas_con_rls,
       to_regclass('fitquest.competition_totals') IS NOT NULL AS vista_ranking,
       has_schema_privilege('anon','fitquest','USAGE') AS acceso_anonimo
FROM pg_tables WHERE schemaname='fitquest';
"""


def build():
    parts = [START]
    for name in FILES:
        parts.append("-- " + name)
        parts.append((ROOT / "migrations" / name).read_text(encoding="utf-8"))
    return "\n".join([*parts, END])


if __name__ == "__main__":
    destination = ROOT / "scripts" / "fitquest-dev.sql"
    destination.write_text(build(), encoding="utf-8")
    print(destination)
