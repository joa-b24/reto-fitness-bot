"""Servidor WSGI privado. Un proceso, sesiones en memoria y PostgreSQL por petición."""
import hashlib
import json
import os
import re
from pathlib import Path
from threading import Lock
from uuid import UUID

import psycopg
from flask import g, request
from werkzeug.local import LocalProxy

from .api import create_app
from .photo_bucket import Bucket
from .dev_sessions import install
from .dev_storage import Storage
from .supabase_dev import client, DEV_HASH

ROOT = Path(__file__).resolve().parents[1]


def validate_directory(directory):
    if not isinstance(directory, dict) or not directory:
        raise ValueError("Falta el directorio privado")
    ids, emails = set(), set()
    for alias, row in directory.items():
        email, uid = row["email"], row["uid"]
        if (not re.fullmatch("[a-z][a-z0-9_]{0,31}", alias) or str(UUID(uid)) != uid
                or not re.fullmatch(r"[^@\s]+@[^@\s]+", email) or email != email.lower()
                or uid in ids or email in emails):
            raise ValueError("Directorio inválido o ambiguo")
        ids.add(uid)
        emails.add(email)


def read_directory(path):
    if path.resolve(strict=True).is_relative_to(ROOT):
        raise ValueError("El mapa debe permanecer fuera del repositorio")

    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("Clave duplicada en el directorio")
        return dict(pairs)

    directory = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)
    validate_directory(directory)
    return directory


def configuration(env):
    origin, ref, host = (env["FQ_"+key] for key in ("ORIGIN", "REF", "DB_HOST"))
    if (not re.fullmatch(r"https://[a-z0-9.-]+(:[0-9]+)?", origin)
            or not re.fullmatch("[a-z]{20}", ref) or hashlib.sha256(ref.encode()).hexdigest() == DEV_HASH):
        raise ValueError("Revisar origen HTTPS y referencia de producción")
    direct = host == f"db.{ref}.supabase.co"
    if not direct and not re.fullmatch(r"aws-\d+-[a-z0-9-]+\.pooler\.supabase\.com", host):
        raise ValueError("Host no permitido")
    path = Path(env["FQ_DIRECTORY"]).resolve(strict=True)
    if env.get("FQ_STORAGE") == "supabase":
        photos = Bucket(ref, env["FQ_PUBLISHABLE_KEY"], int(env.get("FQ_STORAGE_BYTES", "1000000000")))
    elif not env.get("FQ_STORAGE"):
        photos = Path(env["FQ_PHOTOS"]).resolve(strict=True)
        if not photos.is_dir() or photos.is_relative_to(ROOT) or path.is_relative_to(photos):
            raise ValueError("Usar ubicaciones privadas independientes fuera del repositorio")
    else:
        raise ValueError("Proveedor desconocido")
    directory = read_directory(path)
    opts = dict(host=host, port=5432, dbname="postgres", connect_timeout=8, autocommit=True,
                user="fq_app" if direct else "fq_app."+ref, password=env["FQ_DB_PASSWORD"],
                sslmode="verify-full", sslrootcert=env["FQ_CA"], prepare_threshold=None)
    if not opts["password"] or (opts["sslrootcert"] != "system" and not Path(opts["sslrootcert"]).is_file()):
        raise ValueError("Falta la credencial de ejecución o el certificado")
    auth = client(ref+".supabase.co", env["FQ_PUBLISHABLE_KEY"])
    return origin,directory,photos,auth,opts


def create():
    origin,directory,photos,auth,opts = configuration(os.environ)
    return application(origin,directory,photos,auth,lambda: psycopg.connect(**opts))


class Rows:
    def __init__(self, rows):
        self.rows = rows

    def get_all_records(self):
        return self.rows


def application(origin, directory, photos, auth, connect, *, release_connection=None):
    validate_directory(directory)
    build = ROOT/"static"/"release"
    if 'data-lab="production"' not in (build/"index.html").read_text(encoding="utf8"):
        raise ValueError("Compila la interfaz de producción")

    def connection():
        if "db" not in g:
            g.db = connect()
        return g.db

    def sheet(key):
        if key in ("Datos", "Metas", "Leaderboard", "LeaderboardTotal"):
            return storage.sheet(key)
        if key == "Fotos":
            return Rows([{"Usuario":g.account, "Fecha":r["fecha"][:10], "Tipo":"progreso"}
                         for r in app.view_functions["planning.api_fotos_get"]()])
        if key == "Checkpoints":
            return Rows([dict(details, Fecha=day.isoformat(), Título=title)
                         for day,title,details in connection().execute(
                             "SELECT due_on,title,details FROM fitquest.checkpoints ORDER BY due_on")])
        raise LookupError("Ruta heredada sin adaptador")

    app = create_app(sheet_provider=sheet, build_dir=build)
    app.config.update(DEV_ORIGIN=origin, DEV_COOKIE="__Secure-fq", FQ_DIRECTORY=directory,
                      DEMO_PHOTOS=None if isinstance(photos, Bucket) else photos,
                      PHOTO_BUCKET=photos if isinstance(photos, Bucket) else None, WEBP_PHOTOS=True)
    app.extensions["response_cache"].revision = lambda: g.account_id

    @app.teardown_appcontext
    def disconnect(_):
        db = g.pop("db", None)
        if db is not None:
            if release_connection:
                release_connection(db)
            else:
                db.close()

    with app.app_context():
        storage = Storage(LocalProxy(connection), extended=True, release=True)
        profiles = dict(connection().execute("SELECT id,display_name FROM fitquest.profiles"))
        if profiles:
            raise RuntimeError("El rol no debe leer perfiles sin sesión")
        for name, account in directory.items():
            with connection().transaction():
                connection().execute("SELECT set_config('fitquest.uid',%s,true)", (account["uid"],))
                if connection().execute("SELECT display_name FROM fitquest.profiles").fetchall() != [(name,)]:
                    raise ValueError("Revisar el mapa de perfiles activos")

    # Serializar renovación, cambio de cuenta y cierre para una misma cookie.
    locks = [Lock() for _ in range(64)]

    @app.before_request
    def serialize():
        if request.path.startswith("/api/"):
            sid = request.cookies.get(app.config["DEV_COOKIE"])
            lock = locks[hash(sid) % len(locks)]
            lock.acquire()
            g.session_lock = lock

    @app.teardown_request
    def unlock(_):
        lock = g.pop("session_lock", None)
        if lock:
            lock.release()

    @app.get("/healthz")
    def healthz():
        connection().execute("SELECT 1 FROM fitquest.profiles LIMIT 0")
        return {"ok":True}

    @app.after_request
    def private_headers(response):
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    install(app, auth, storage.active, storage.is_admin)
    @app.before_request
    def allow_parallel_reads():
        # La identidad y el alcance ya se fijaron en g. Las escrituras siguen serializadas.
        if request.method == "GET" and g.get("account") and not request.path.startswith("/api/auth/"):
            unlock(None)

    storage.install(app)
    return app
