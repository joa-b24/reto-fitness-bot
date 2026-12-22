"""Una instancia de la web y del bot 2.0 detrás del HTTPS de Render."""
from difflib import get_close_matches
import logging
import os
from threading import Thread
from time import sleep

import psycopg
from backend.release import application, configuration
from backend.services.discord_runtime import create_client

LOG = logging.getLogger(__name__)


def resolve_channels(guild):
    channels = {}
    for name in ("retos","registro-diario","sistema-bot","estadisticas"):
        matches = [c for c in guild.text_channels if c.name==name]
        if name=="estadisticas" and not matches:
            continue
        if len(matches)!=1:
            raise ValueError("Revisa el canal #"+name)
        channel = matches[0]
        permissions = channel.permissions_for(guild.me)
        if not (permissions.view_channel and permissions.send_messages and
                (name!="retos" or permissions.attach_files)):
            raise ValueError("Revisa los permisos en #"+name)
        channels[name] = channel.id
    return channels


def bot(token, guild, opts, password):
    worker = dict(opts,user=opts["user"].replace("fq_app","fq_discord",1),password=password)
    while True:
        try:
            with psycopg.connect(**worker) as registry, psycopg.connect(**opts) as db:
                if registry.execute("SELECT pg_try_advisory_lock(114506, 2)").fetchone()[0]:
                    registry.execute("SELECT event_key FROM fitquest.discord_runs LIMIT 0")
                    client = create_client(registry,db,guild,{},resolve_channels=resolve_channels)
                    client.run(token,log_handler=None)
        except Exception as error:
            LOG.error("Discord desconectado (%s). Reintento en 30 segundos.",type(error).__name__)
        sleep(30)


REQUIRED = ("FQ_ORIGIN", "FQ_REF", "FQ_DB_HOST", "FQ_DB_PASSWORD",
            "FQ_PUBLISHABLE_KEY", "FQ_CA", "FQ_DIRECTORY", "FQ_STORAGE",
            "TOKEN", "FQ_DISCORD_GUILD_ID", "FQ_DISCORD_PASSWORD", "PORT")


def check_environment(env):
    issues = []
    # Solo emitir nombres conocidos. Una clave pegada como nombre también es privada.
    normalized = {name.strip().upper() for name in env}
    for key in REQUIRED:
        if key in env:
            if not env[key].strip():
                issues.append(key + " vacía")
        elif key in normalized:
            issues.append(key + " con espacios o mayúsculas distintas")
        elif get_close_matches(key, normalized, n=1, cutoff=0.89):
            issues.append(key + " ausente (hay un nombre parecido)")
        else:
            issues.append(key + " ausente")
    if issues:
        raise SystemExit("Revisa Environment en Render · " + " · ".join(issues))


def main():
    from waitress import serve
    logging.basicConfig(level=logging.INFO,format="%(levelname)s %(message)s")
    logging.getLogger("discord").setLevel(logging.CRITICAL)
    check_environment(os.environ)
    from psycopg_pool import ConnectionPool
    origin,directory,photos,auth,opts = configuration(os.environ)
    pool = ConnectionPool(kwargs=opts,min_size=1,max_size=4,max_idle=90,timeout=10,
                          check=ConnectionPool.check_connection,open=True)
    app = application(origin,directory,photos,auth,pool.getconn,release_connection=pool.putconn)
    token = os.environ["TOKEN"].strip()
    guild = int(os.environ["FQ_DISCORD_GUILD_ID"])
    password = os.environ["FQ_DISCORD_PASSWORD"]
    if not token or guild<=0 or not password or password==opts["password"]:
        raise SystemExit("Revisa servidor, token y credenciales independientes del bot.")
    Thread(target=bot,args=(token,guild,opts,password),daemon=True,name="discord").start()
    serve(app,host="0.0.0.0",port=int(os.environ["PORT"]),url_scheme="https",threads=4)


if __name__=="__main__":
    main()
