"""Copias de la aplicación en un volumen privado. Nunca restaura en producción."""
import argparse
from getpass import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import sys
import subprocess
import tempfile
from uuid import UUID

import psycopg
from psycopg import sql

from backend.photo_bucket import BUCKET, Bucket, NAME
from backend.supabase_dev import DEV_HASH

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


class BackupError(Exception):
    """Solo admite mensajes controlados, sin rutas, SQL ni datos del entorno."""


def command(env, *args):
    step = args[0] if args[0] != "pg_ctl" else "pg_ctl " + args[-1]
    # El servidor iniciado por pg_ctl puede heredar descriptores de salida.
    result = subprocess.run(args, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL if args[0] == "pg_ctl" else subprocess.PIPE)
    if result.returncode:
        detail = (result.stderr or b"").lower()
        reason = ""
        if b"role " in detail and b"does not exist" in detail:
            reason = " Falta un rol en el ensayo."
        elif b"already exists" in detail:
            reason = " Ya existe un objeto en el destino."
        elif b"permission denied" in detail or b"access is denied" in detail:
            reason = " Acceso denegado."
        elif b"no space left" in detail:
            reason = " Espacio insuficiente."
        elif b"unsupported version" in detail:
            reason = " Versión de archivo incompatible."
        raise BackupError(f"Falló {step} (código {result.returncode}).{reason}")


def environment():
    return {k:v for k,v in os.environ.items() if not k.upper().startswith(
        ("PG", "FQ_", "SUPABASE_", "PSQL"))}


def counts(db):
    tables = db.execute("SELECT tablename FROM pg_tables WHERE schemaname='fitquest'").fetchall()
    return {name: db.execute(sql.SQL("SELECT count(*) FROM fitquest.{}").format(
        sql.Identifier(name))).fetchone()[0] for name, in tables}


def inventory(db):
    return db.execute("SELECT name,version FROM storage.objects WHERE bucket_id=%s ORDER BY name",
                      (BUCKET,)).fetchall()


def capture(root, db, env, bucket):
    root.mkdir(mode=0o700)
    with db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        snap = db.execute("SELECT pg_export_snapshot()").fetchone()[0]
        tables = counts(db)
        users = [str(row[0]) for row in db.execute("SELECT id FROM auth.users ORDER BY id")]
        media = inventory(db)
        command(env, "pg_dump", "-w", "-Fc", "--snapshot="+snap, "-n", "public",
                "-n", "fitquest", "-f", root/"app.dump")
    hashes = {"app.dump": sha(root/"app.dump")}
    for key, _ in media:
        uid, name = key.split("/")
        if str(UUID(uid)) != uid or uid not in users or not NAME.fullmatch(name):
            raise ValueError("Objeto de Storage inesperado")
        path = root/uid/name
        path.parent.mkdir(mode=0o700, exist_ok=True)
        with path.open("xb") as file:
            file.write(bucket.object(uid, name))
        hashes[key] = sha(path)
    if inventory(db) != media:
        raise ValueError("Cambió el inventario durante la copia")
    (root/"manifest.json").write_text(json.dumps(dict(files=hashes, tables=tables, users=users)),
                                      encoding="utf8")


def verify(root):
    manifest = json.loads((root/"manifest.json").read_text(encoding="utf8"))
    paths = list(root.rglob("*"))
    if any(p.is_symlink() for p in paths):
        raise ValueError("Enlace inesperado")
    actual = {p.relative_to(root).as_posix(): sha(p) for p in paths
              if p.is_file() and p != root/"manifest.json"}
    if "app.dump" not in actual or actual != manifest["files"]:
        raise ValueError("Copia incompleta o dañada")
    return manifest


def portable_schema(schema):
    """Omitir solo la opción de columna del proveedor en el esquema temporal."""
    return re.sub(
        rb'(?m)^ALTER TABLE ONLY fitquest\.[a-z_][a-z_0-9]* ALTER COLUMN '
        rb'(?:[a-z_][a-z_0-9]*|"[a-z_][a-z_0-9]*") SET \(pg_attver=[0-9]+\);\r?$',
        b"", schema)


def restore(root, destination, *, on_restored=None):
    """Comprueba la recuperación en un clúster nuevo y efímero en loopback."""
    manifest = verify(root)
    destination.mkdir(mode=0o700)
    env = environment()
    for path in root.iterdir():
        if path.is_dir():
            if str(UUID(path.name)) != path.name:
                raise ValueError("Ruta inválida")
            shutil.copytree(path,destination/path.name)
    if any(sha(destination/name) != value for name,value in manifest["files"].items()
           if name != "app.dump"):
        raise ValueError("Imágenes sin restaurar")
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        tmp = Path(tmp)
        data = tmp/"db"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port = str(sock.getsockname()[1])
        secret = secrets.token_hex(24)
        pw = tmp/"bootstrap"
        pw.write_text(secret, encoding="ascii")
        command(env,"initdb","-D",data,"--pwfile",pw,"-U","fixture","-A","scram-sha-256",
                "--no-locale","-E","UTF8")
        pw.unlink()
        ctl = ("pg_ctl","-D",data,"-w")
        env.update(PGHOST="127.0.0.1",PGPORT=port,PGUSER="fixture",PGDATABASE="postgres",
                   PGPASSWORD=secret)
        try:
            command(env,*ctl,"-l",tmp/"server.log","-o",
                    f"-h 127.0.0.1 -p {port} -c log_min_error_statement=panic","start")
            with psycopg.connect(host="127.0.0.1",port=port,user="fixture",dbname="postgres",
                                  password=secret,autocommit=True) as db:
                db.execute((ROOT/"tests/sql/bootstrap.sql").read_text(encoding="utf8"))
                db.execute((ROOT/"tests/sql/media_fixture.sql").read_text(encoding="utf8"))
                db.execute("CREATE ROLE fq_app; CREATE ROLE fq_discord")
                # Los permisos de public pueden referenciar roles globales que
                # pg_dump no exporta. Se crean solo en este clúster desechable.
                db.execute("CREATE ROLE postgres NOLOGIN; CREATE ROLE supabase_admin NOLOGIN; "
                           "CREATE ROLE service_role NOLOGIN")
                for i, uid in enumerate(manifest["users"]):
                    db.execute("INSERT INTO auth.users VALUES (%s,%s) ON CONFLICT(id) DO NOTHING",
                               (UUID(uid),f"restored{i}@example.invalid"))
                db.execute("ALTER SCHEMA public RENAME TO fixture_public")
                archive = root/"app.dump"
                schema = tmp/"schema.sql"
                command(env,"pg_restore","--no-owner","--section=pre-data","-f",schema,archive)
                original = schema.read_bytes()
                portable = portable_schema(original)
                sections = []
                if portable != original:
                    schema.write_bytes(portable)
                    command(env,"psql","-X","-w","-1","-v","ON_ERROR_STOP=1","-d","postgres","-f",schema)
                    sections = ["--section=data","--section=post-data"]
                command(env,"pg_restore","-w","-e","-1","--no-owner",*sections,"-d","postgres",archive)
                if any(db.execute("SELECT rolcanlogin OR rolsuper OR rolbypassrls FROM pg_roles "
                                  "WHERE rolname IN ('postgres','supabase_admin','service_role') "
                                  "AND (rolcanlogin OR rolsuper OR rolbypassrls)")):
                    raise ValueError("Privilegios inesperados en el ensayo")
                if counts(db) != manifest["tables"]:
                    raise ValueError("Diferencias de tablas")
                if on_restored is not None:
                    db.execute("SET fitquest.rehearsal='on'")
                    on_restored(db)
        finally:
            if (data/"postmaster.pid").exists():
                command(env,*ctl,"-m","fast","stop")


def installation_connection():
    if not sys.stdin.isatty():
        raise ValueError("Usa una terminal privada interactiva")
    ref = os.environ["FQ_REF"]
    host = os.environ["FQ_DB_HOST"]
    direct = host == f"db.{ref}.supabase.co"
    if (not re.fullmatch("[a-z]{20}",ref) or hashlib.sha256(ref.encode()).hexdigest()==DEV_HASH
            or not (direct or re.fullmatch(r"aws-\d+-[a-z0-9-]+\.pooler\.supabase\.com",host))):
        raise ValueError("Destino inválido")
    env = environment()
    password = getpass("Contraseña PostgreSQL de fitquest (usuario postgres): ")
    if not password or password.startswith(("sb_secret_", "sb_publishable_")) or any(c in password for c in "\r\n\x00"):
        raise BackupError("Revisar la contraseña de PostgreSQL. Las claves de API se usan por separado.")
    params = dict(host=host, port="5432", dbname="postgres", sslmode="verify-full",
                  sslrootcert=os.environ["FQ_CA"], user="postgres" if direct else "postgres."+ref,
                  password=password)
    env.update({"PG"+key.upper():value for key,value in params.items()})
    env["PGDATABASE"] = env.pop("PGDBNAME")
    return psycopg.connect(**params,connect_timeout=10,autocommit=True),env,ref


def remote(root):
    connection,env,ref = installation_connection()
    with connection as db:
        db.execute("SET default_transaction_read_only=on")
        key = getpass("Clave secreta de Storage solo para esta copia: ") if inventory(db) else ""
        capture(root, db, env, Bucket(ref,key))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation",choices=["capture","verify","restore"])
    parser.add_argument("folder",type=Path)
    parser.add_argument("--destination",type=Path)
    args = parser.parse_args()
    root = args.folder.resolve()
    if root.is_relative_to(ROOT) or ROOT.is_relative_to(root):
        parser.error("Usa una carpeta privada fuera del repositorio")
    if args.operation == "capture":
        remote(root)
    if args.operation == "restore":
        if not args.destination:
            parser.error("Indica --destination con una carpeta nueva")
        dest = args.destination.resolve()
        if dest.is_relative_to(ROOT) or dest.is_relative_to(root):
            parser.error("Elige otra ubicación privada")
        restore(root,dest)
    manifest = verify(root)
    print("Operación completada. Tablas de FitQuest:",len(manifest["tables"]),
          "Imágenes:",len(manifest["files"])-1)


if __name__ == "__main__":
    try:
        main()
    except BackupError as error:
        raise SystemExit(f"Operación incompleta. {error}") from None
    except Exception as error:
        raise SystemExit("Operación incompleta. Revisar destino y copia. "+type(error).__name__) from None
