"""Asistente interactivo de 3D. Únicamente para el proyecto de desarrollo autorizado."""
from getpass import GetPassWarning, getpass
from pathlib import Path
import sys
import argparse
import warnings

import psycopg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.supabase_dev import CheckError, dev_host
from backend.dev_connection import connection_options, connect_dev, diagnosis


def configure(db, password, extended=False):
    if len(password) < 20 or len(password.encode()) > 80 or not password.isascii() or not password.isprintable():
        raise ValueError("Usa de 20 a 80 caracteres ASCII imprimibles.")
    with db.transaction():
        db.execute("SET LOCAL lock_timeout = '5s'")
        db.execute("SET LOCAL statement_timeout = '30s'")
        db.execute("SELECT pg_advisory_xact_lock(273041)")
        for name in (["dev_storage", "dev_features", "dev_modules"] if extended else ["dev_storage"]):
            sql = (ROOT / "scripts" / (name + ".sql")).read_text(encoding="utf8")
            pre, start, sql = sql.partition("BEGIN;")
            sql, end, tail = sql.rpartition("COMMIT;")
            if not start or not end or tail.strip() or not pre.startswith("--"):
                raise ValueError("Lote de ensayo inesperado")
            db.execute(sql)
        if extended:
            from scripts.lab_catalog import seed
            seed(db)
        # SCRAM generado en el cliente para evitar incluir la contraseña en texto plano en SQL.
        verifier = db.pgconn.encrypt_password(password.encode(), b"fq_dev_app", b"scram-sha-256")
        db.execute(psycopg.sql.SQL("ALTER ROLE fq_dev_app LOGIN PASSWORD {}").format(
            psycopg.sql.Literal(verifier.decode("ascii"))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Solo consultar estado del rol")
    args = parser.parse_args()
    warnings.simplefilter("error", GetPassWarning)
    if not sys.stdin.isatty():
        sys.exit("Se necesita una terminal interactiva.")
    ref = input("Project ID de fitquest-dev: ").strip()
    dev_host(ref)
    opts = connection_options(ref)
    secret = getpass("Contraseña de base de datos postgres de fitquest-dev (solo configuración): ")
    if not secret:
        sys.exit("Se requiere la contraseña de la base de desarrollo.")
    owner = opts["user"].replace("fq_dev_app", "postgres", 1)
    stage = "1/3 · conexión postgres"
    try:
        with connect_dev({**opts, "user": owner}, secret) as db:
            stage = "1/3 · consulta de estado"
            row = db.execute("SELECT rolcanlogin FROM pg_roles WHERE rolname='fq_dev_app'").fetchone()
            print("Conexión postgres OK. Rol fq_dev_app " +
                  ("ausente." if row is None else "activo." if row[0] else "sin permiso de inicio."))
            if args.check:
                print("Diagnóstico de solo lectura finalizado.")
                return
            if row is None:
                password = getpass("Elige una contraseña nueva para fq_dev_app (20–80 caracteres ASCII): ")
                if password == secret or password != getpass("Repite la contraseña del rol: "):
                    sys.exit("Usa dos contraseñas distintas y confirma la nueva.")
                stage = "2/3 · aplicación y confirmación del lote"
                configure(db, password)
                print("Lote 3D confirmado.")
            elif row[0]:
                print("No se repetirá el lote ni se cambiará la contraseña.")
                password = getpass("Contraseña existente de fq_dev_app: ")
                if not password:
                    sys.exit("Verificación cancelada.")
            else:
                sys.exit("Rol sin acceso. Revisar antes de habilitarlo.")
        stage = "3/3 · conexión fq_dev_app"
        with connect_dev(opts, password) as db:
            stage = "3/3 · comprobación de permisos"
            if db.execute("SELECT current_user, count(*) FROM fitquest.profiles").fetchone() != ("fq_dev_app", 0):
                sys.exit("Verifica el rol y sus políticas. No repitas el lote.")
        print("3D preparada. Acceso limitado verificado. No repitas el lote.")
    except psycopg.Error as exc:
        sys.exit(f"{stage} ({exc.sqlstate or type(exc).__name__}). {diagnosis(exc)}")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt, GetPassWarning, ValueError, CheckError):
        sys.exit("Entrada cancelada o inválida. Comprueba el proyecto y los datos locales.")
