"""Habilitar el rol dedicado sin iniciar el bot ni modificar la web."""
from getpass import getpass
from pathlib import Path
import os
from uuid import UUID

import psycopg
from backend.release import read_directory
from scripts.release_backup import installation_connection


def enable(db, directory, password):
    with db.transaction():
        if db.execute("""SELECT current_user='postgres' AND current_database()='postgres'
            AND EXISTS (SELECT FROM fitquest.migration_records WHERE source='snapshot')
            AND EXISTS (SELECT FROM pg_roles WHERE rolname='fq_app' AND rolcanlogin)
            AND EXISTS (SELECT FROM pg_roles WHERE rolname='fq_discord' AND NOT rolsuper
                       AND NOT rolbypassrls AND NOT rolcreaterole AND NOT rolcreatedb)""").fetchone() != (True,):
            raise SystemExit("Revisar el destino, la importación y los permisos.")
        expected = {(UUID(row["uid"]),name) for name,row in directory.items()}
        if len(expected)!=2 or set(db.execute("SELECT id,display_name FROM fitquest.profiles WHERE active")) != expected:
            raise SystemExit("El directorio no corresponde a los perfiles activos.")
        if db.execute("SELECT rolcanlogin FROM pg_roles WHERE rolname='fq_discord'").fetchone()[0]:
            print("El rol ya estaba activo. Se conserva su contraseña.")
            return
        verifier = db.pgconn.encrypt_password(password.encode(), b"fq_discord", b"scram-sha-256")
        db.execute(psycopg.sql.SQL("ALTER ROLE fq_discord LOGIN PASSWORD {}").format(
            psycopg.sql.Literal(verifier.decode("ascii"))))


def main():
    directory = read_directory(Path(os.environ["FQ_DIRECTORY"]))
    connection,admin,ref = installation_connection()
    with connection as db:
        password = getpass("Nueva contraseña exclusiva de fq_discord para Render: ")
        if (not password or password == admin["PGPASSWORD"] or password.startswith("sb_")
                or password != getpass("Repite la contraseña de fq_discord: ")):
            raise SystemExit("Revisa la contraseña exclusiva de fq_discord.")
        enable(db,directory,password)
    host = os.environ["FQ_DB_HOST"]
    user = "fq_discord" if host.startswith("db.") else "fq_discord."+ref
    with psycopg.connect(user=user,host=host,dbname="postgres",port=5432,password=password,
                         sslmode="verify-full",sslrootcert=os.environ["FQ_CA"],connect_timeout=10) as db:
        db.execute("SELECT event_key FROM fitquest.discord_runs LIMIT 0")
    print("Acceso de Discord listo. Arranca el bot desde Render.")


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit("Revisa la configuración del rol de Discord. "+type(exc).__name__) from None
