"""Laboratorio local persistente sin Supabase, Google Sheets ni Discord."""
from contextlib import contextmanager
from hashlib import md5
import getpass
import os
from pathlib import Path
import secrets
import socket
import subprocess
from tempfile import TemporaryDirectory
from uuid import UUID
import warnings

import psycopg

from demo_auth import ROOT, ACCOUNTS, preview, build
from backend.dev_storage import Storage
from backend.supabase_dev import CheckError
from scripts.configure_dev import configure


class OfflineAuth:
    def __init__(self):
        self.codes = {name: secrets.token_hex(3) for name in ACCOUNTS}
        self.tokens = {}

    def __call__(self, path, token=None, body=None):
        if path == "token?grant_type=password":
            account = body["email"].split("@")[0]
            if account not in self.codes or not secrets.compare_digest(
                    self.codes[account].encode(), body["password"].encode()):
                raise CheckError("Acceso de ensayo rechazado", 401)
            token = secrets.token_urlsafe(32)
            self.tokens[token] = account
            return dict(user=self("user", token), access_token=token, refresh_token=token, expires_in=3600)
        if path == "token?grant_type=refresh_token":
            old = body["refresh_token"]
            user = self("user", old)
            token = secrets.token_urlsafe(32)
            self.tokens[token] = self.tokens.pop(old)
            return dict(user=user, access_token=token, refresh_token=token, expires_in=3600)
        if path == "logout?scope=local":
            self.tokens.pop(token, None)
            return {}
        if path != "user" or token not in self.tokens:
            raise CheckError("Acceso de ensayo rechazado", 401)
        name = self.tokens[token]
        fixture = str(ACCOUNTS.index(name)+1).encode()
        return dict(id=str(UUID(md5(fixture, usedforsecurity=False).hexdigest())), role="authenticated",
                    email=name+"@fitquest.example", email_confirmed_at="demo")


@contextmanager
def cluster(base, password):
    """Arranca exclusivamente el directorio de ensayo creado por esta función."""
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("PG","PSQL"))}
    data, marker = base/"db", base/"ready-v1"
    first = not base.exists()
    if not first and (not marker.is_file() or not (data/"PG_VERSION").is_file()):
        raise RuntimeError("Directorio de ensayo incompleto o ajeno. No se modificó.")
    if (data/"postmaster.pid").exists():
        raise RuntimeError("El laboratorio ya está en ejecución. Cierra la primera terminal con Ctrl+C.")

    def run(*cmd):
        subprocess.run(cmd, cwd=base, check=True, env=env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL)

    if first:
        base.mkdir(parents=True)
        bootstrap = secrets.token_urlsafe(32)
        with TemporaryDirectory() as tmp:
            pw = Path(tmp)/"bootstrap"
            pw.write_text(bootstrap,encoding="ascii")
            run("initdb","-D",data,"-U","fixture","-A","scram-sha-256",
                "--pwfile="+str(pw),"--no-locale","-E","UTF8")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    ctl = ("pg_ctl","-D",data,"-w")
    run(*ctl,"-l",base/"server.log","-o",f"-h 127.0.0.1 -p {port}","start")
    try:
        opts = dict(host="127.0.0.1",hostaddr="127.0.0.1",port=port,dbname="postgres",
                    autocommit=True,connect_timeout=5)
        if first:
            with psycopg.connect(**opts,user="fixture",password=bootstrap) as admin:
                admin.execute((ROOT/"tests/sql/bootstrap.sql").read_text(encoding="utf8"))
                from scripts.prepare_dev import build as migrations
                admin.execute(migrations())
                admin.execute((ROOT/"scripts/dev_profiles.sql").read_text(encoding="utf8"))
                configure(admin,password,extended=True)
                admin.execute((ROOT/"scripts/dev_hard75.sql").read_text(encoding="utf8"))
                admin.execute((ROOT/"scripts/dev_diary.sql").read_text(encoding="utf8"))
                for script in ("dev_hard75_access.sql","dev_training.sql","dev_training_sample.sql","dev_competition.sql","dev_competition_sample.sql","dev_discord.sql"):
                    admin.execute((ROOT/"scripts"/script).read_text(encoding="utf8"))
            marker.touch()
        with psycopg.connect(**opts,user="fq_dev_app",password=password) as db:
            yield db
    finally:
        run(*ctl,"-m","fast","stop")


def main():
    warnings.simplefilter("error", getpass.GetPassWarning)
    base = Path(os.environ["LOCALAPPDATA"])/"FitQuest"/"demo-v3"
    first = not base.exists()
    print("Laboratorio local · datos ficticios · no introduzcas contraseñas de Supabase.")
    password = getpass.getpass("Elige una clave local de 20 a 80 caracteres ASCII: " if first
                               else "Clave local del laboratorio: ")
    if first and (not 20 <= len(password) <= 80 or not password.isascii() or not password.isprintable()
                  or password != getpass.getpass("Confirma la clave local: ")):
        raise SystemExit("Clave no válida o distinta.")
    try:
        with cluster(base,password) as db, TemporaryDirectory(dir=ROOT/"frontend") as tmp:
            folder = Path(tmp)
            build(folder, ACCOUNTS, persistent=True, extended=True)
            auth = OfflineAuth()
            app = preview(folder,auth,Storage(db,extended=True))
            app.config["DEMO_PHOTOS"] = base / "photos"
            app.config["DEV_ORIGIN"] = "http://127.0.0.1:8082"
            print("Solo demo local ·",app.config["DEV_ORIGIN"],"· códigos de acceso válidos durante esta ejecución")
            for name, code in auth.codes.items():
                print(name, code)
            app.run(host="127.0.0.1",port=8082,debug=False,use_reloader=False,threaded=False)
    except psycopg.OperationalError:
        raise SystemExit("No se pudo abrir el laboratorio. Verifica la clave local y el servidor PostgreSQL.")


if __name__ == "__main__":
    main()
