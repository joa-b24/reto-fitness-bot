"""Activación privada de la web después del corte. No inicia Discord."""
from getpass import getpass
import os
from pathlib import Path
import sys
from uuid import UUID

import psycopg
from psycopg import sql

from backend.release import ROOT, application, configuration
from scripts.check_deployment import assets, smoke
from scripts.release_backup import installation_connection


def enable(db, directory, password):
    with db.transaction():
        if db.execute("""SELECT current_user='postgres' AND current_database()='postgres'
            AND (SELECT count(*)=1 FROM fitquest.migration_records WHERE source='snapshot')
            AND EXISTS (SELECT FROM fitquest.daily_logs)
            AND (SELECT count(*)=2 FROM pg_roles WHERE rolname IN ('fq_app','fq_discord')
                 AND NOT rolsuper AND NOT rolbypassrls AND NOT rolcreaterole
                 AND (rolname='fq_app' OR NOT rolcanlogin))""").fetchone() != (True,):
            raise SystemExit("Revisar el destino, la importación y los roles. No se modificó el acceso.")
        expected = {(UUID(row["uid"]),name) for name,row in directory.items()}
        if len(expected)!=2 or set(db.execute("SELECT id,display_name FROM fitquest.profiles WHERE active")) != expected:
            raise SystemExit("El directorio no corresponde a los perfiles activos.")
        if db.execute("SELECT rolcanlogin FROM pg_roles WHERE rolname='fq_app'").fetchone()[0]:
            print("fq_app ya tiene acceso. Se conserva su contraseña.")
            return
        verifier = db.pgconn.encrypt_password(password.encode(), b"fq_app", b"scram-sha-256")
        db.execute(sql.SQL("ALTER ROLE fq_app LOGIN PASSWORD {}").format(sql.Literal(verifier.decode("ascii"))))


def main():
    if not sys.stdin.isatty():
        raise SystemExit("Usa una terminal privada interactiva.")
    assets(ROOT/"static"/"release")
    env = dict(os.environ, FQ_STORAGE="supabase")
    env["FQ_DIRECTORY"] = str(Path(env["FQ_DIRECTORY"]).with_name("directory-web.json"))
    env["FQ_PUBLISHABLE_KEY"] = getpass("Clave publicable de fitquest (sb_publishable_...): ").strip()
    if not env["FQ_PUBLISHABLE_KEY"].startswith("sb_publishable_"):
        raise SystemExit("Usa la clave publicable de fitquest.")
    password = getpass("Contraseña exclusiva de fq_app (guárdala para Render): ")
    if not password or password.startswith("sb_") or password != getpass("Repite la contraseña de fq_app: "):
        raise SystemExit("Revisa la contraseña de fq_app.")
    env["FQ_DB_PASSWORD"] = password
    origin,directory,photos,auth,opts = configuration(env)
    connection,admin,_ = installation_connection()
    with connection as db:
        if password == admin["PGPASSWORD"]:
            raise SystemExit("Elige una contraseña de fq_app distinta de la de postgres.")
        enable(db,directory,password)
    print("Acceso web habilitado. Iniciando la web en privado.")
    app = application(origin,directory,photos,auth,lambda: psycopg.connect(**opts))
    smoke(app,origin)
    print("Web privada lista para Render. Discord permanece apagado.")


if __name__ == "__main__":
    try:
        main()
    except KeyError as exc:
        name = exc.args[0]
        raise SystemExit("Falta configuración. " + (name if name in
            ("FQ_DIRECTORY","FQ_REF","FQ_DB_HOST","FQ_ORIGIN","FQ_CA") else "Revisa el directorio.")) from None
    except Exception as exc:
        raise SystemExit("Activación incompleta. " + type(exc).__name__ +
                         " " + (getattr(exc,"sqlstate",None) or "")) from None
