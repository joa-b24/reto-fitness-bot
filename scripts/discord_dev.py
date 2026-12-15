"""Instalación y ejecución explícitas de Discord solo en el proyecto ficticio."""
import argparse
from getpass import getpass, GetPassWarning
from pathlib import Path
import sys
import warnings

import psycopg

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.dev_connection import connection_options, connect_dev
from backend.supabase_dev import CheckError
from backend.services.discord_runtime import create_client


def install(db,password):
    if not 20<=len(password)<=80 or not password.isascii() or not password.isprintable():
        raise ValueError()
    sql=(ROOT/"scripts/dev_discord.sql").read_text(encoding="utf8")
    with db.transaction():
        if db.execute("SELECT to_regrole('fq_dev_discord') IS NOT NULL").fetchone()[0]:
            raise ValueError()
        db.execute(sql.split("BEGIN;",1)[1].rsplit("COMMIT;",1)[0])
        verifier=db.pgconn.encrypt_password(password.encode(),b"fq_dev_discord",b"scram-sha-256")
        db.execute(psycopg.sql.SQL("ALTER ROLE fq_dev_discord LOGIN PASSWORD {}").format(
            psycopg.sql.Literal(verifier.decode("ascii"))))


def sample(db):
    """Solo contenido de ensayo. Nunca reemplaza un catálogo existente."""
    from backend.services.catalog import install_catalog
    with db.transaction():
        if db.execute("""SELECT count(*) FROM auth.users WHERE lower(email)
            IN ('admin@fitquest.example','demo1@fitquest.example','demo2@fitquest.example',
            'demo3@fitquest.example')""").fetchone()!=(4,) or db.execute(
                "SELECT count(*) FROM auth.users").fetchone()!=(4,):
            raise ValueError()
        if db.execute("""SELECT 1 FROM fitquest.challenges WHERE code NOT LIKE 'demo-%'
                     UNION ALL SELECT 1 FROM fitquest.reward_catalog LIMIT 1""").fetchone():
            raise ValueError()
        labels=[row[0] for row in db.execute("""SELECT c.condition->>'title' FROM fitquest.bingo_cells c
            JOIN fitquest.challenge_instances i ON i.id=c.instance_id WHERE i.challenge_code='demo-bingo'
            AND now() BETWEEN i.starts_at AND i.ends_at ORDER BY c.position""")]
        if len(labels)!=16:
            raise ValueError()
        install_catalog(db,{"Logros":[],"Retos":[
            dict(ID=f"M{i:02}",Nombre=name,Tipo="Mini",Puntos=5) for i,name in enumerate(labels,1)]+[
            dict(ID=key,Nombre=name,Tipo="Semanal",Puntos=10) for key,name in (
                ("RS02","Pasos · diez veces tu meta"),("RS04","Seis noches de ocho horas"),
                ("RS03","Ejercicio · 10,5 veces tu meta"))],
            "Recompensas":[dict(ID="R1",Nombre="Premio de ensayo")],
            "Castigos":[dict(ID="C1",Nombre="Castigo de ensayo")]})
        db.execute("""UPDATE fitquest.profiles SET settings=settings ||
            '{"adjustments":{"pasos":["racha",3]}}'::jsonb WHERE NOT settings ? 'adjustments'""")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    choice=parser.add_mutually_exclusive_group()
    choice.add_argument("--install",action="store_true",help="Instalar una vez el rol y el esquema de ensayo")
    choice.add_argument("--sample",action="store_true",help="Añadir el catálogo ficticio para ensayar sorteos")
    choice.add_argument("--connect",action="store_true",help="Conectar el bot de pruebas y activar envíos")
    args=parser.parse_args()
    warnings.simplefilter("error",GetPassWarning)
    if not sys.stdin.isatty():
        raise SystemExit("Usa una terminal privada.")
    opts=connection_options(input("Project ID de fitquest-dev: ").strip())
    def open_role(role):
        secret=getpass(f"Contraseña de {role} en desarrollo: ")
        if not secret:
            raise ValueError()
        return connect_dev({**opts,"user":opts["user"].replace("fq_dev_app",role,1)},secret)
    if args.sample:
        with open_role("postgres") as owner:
            sample(owner)
        print("Catálogo de ensayo confirmado.")
        return
    if args.install:
        with open_role("postgres") as owner:
            password=getpass("Nueva contraseña de fq_dev_discord (20–80 caracteres ASCII): ")
            if password!=getpass("Confirmar contraseña: "):
                raise ValueError()
            install(owner,password)
        print("Configuración confirmada. El bot sigue apagado.")
        return
    with open_role("fq_dev_app") as db, open_role("fq_dev_discord") as registry:
        if db.execute("SELECT current_user").fetchone()!=("fq_dev_app",) or registry.execute(
                "SELECT current_user").fetchone()!=("fq_dev_discord",):
            raise ValueError()
        registry.execute("SELECT event_key FROM fitquest.discord_runs LIMIT 0")
        row=registry.execute("""SELECT count(*) FILTER(WHERE kind='mini'),
             count(*) FILTER(WHERE kind='weekly'),
             EXISTS(SELECT FROM fitquest.reward_catalog WHERE kind='reward'),
             EXISTS(SELECT FROM fitquest.reward_catalog WHERE kind='consequence')
             FROM fitquest.challenges WHERE code NOT LIKE 'demo-%'""").fetchone()
        print("Conexiones correctas. Catálogo suficiente para sorteos:",row[0]>=16 and row[1]>=3 and all(row[2:]))
        if not args.connect:
            return
        guild=int(input("ID del servidor privado de pruebas: "))
        channels={name:int(input(f"ID del canal de ensayo {name}: "))
                  for name in ("retos","sistema-bot","registro-diario")}
        if guild<=0 or min(channels.values())<=0 or len(set(channels.values()))!=len(channels):
            raise ValueError()
        client=create_client(registry,db,guild,channels)
        token=getpass("Token del bot exclusivo de desarrollo: ")
        if not token:
            raise ValueError()
        client.run(token,log_handler=None)


if __name__=="__main__":
    try:
        main()
    except (CheckError,ValueError,EOFError,GetPassWarning,psycopg.Error):
        sys.exit("No se confirmó la operación. Revisa el entorno y el estado del rol antes de repetirla.")
