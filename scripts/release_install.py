"""Corte asistido. Sin --apply la conexión remota solo admite lectura."""
import argparse
from datetime import datetime
from getpass import getpass
from hashlib import sha256
import json
import os
import re
import time

import psycopg
from gspread.exceptions import APIError
from pathlib import Path
from uuid import UUID
from zoneinfo import ZoneInfo

from backend.photo_bucket import Bucket, BUCKET
from backend.release import ROOT, read_directory
from scripts.history_rehearsal import digest
from scripts.release_audit import audit, check_totals
from scripts.release_backup import BackupError, capture, installation_connection, inventory, restore, verify
from scripts.release_cutover import _transfer, BASE, TABLES
from scripts.release_import import migrate, selected_history, snapshot
from scripts.release_media import prepare_images, verify_images
from scripts.sheets_sample import source


class Stop(Exception):
    """Solo mensajes fijos o conteos agregados."""


def pending(tabs, now):
    return sum(datetime.fromisoformat(row["Fecha fin válida"]).replace(tzinfo=now.tzinfo) >= now
               for row in tabs["RetosHistóricos"])


def validate_destination(db, directory):
    if db.execute("""SELECT current_database()='postgres' AND current_user='postgres'
        AND (SELECT count(*)=2 FROM pg_roles WHERE rolname IN ('fq_app','fq_discord')
             AND NOT rolcanlogin AND NOT rolbypassrls AND NOT rolsuper)
        AND (SELECT count(*)=2 FROM pg_policies WHERE schemaname='storage'
             AND tablename='objects' AND policyname IN ('fq_media_create','fq_media_read'))
        AND (SELECT count(*)=2 FROM fitquest.seasons)
        AND (SELECT count(*)=6 FROM fitquest.competition_periods)
        AND NOT EXISTS(SELECT FROM fitquest.winner_reviews)
        AND EXISTS(SELECT FROM storage.buckets WHERE id=%s AND NOT public
                   AND file_size_limit IN (200000,204800) AND allowed_mime_types=ARRAY['image/webp']::text[])""",
                  (BUCKET,)).fetchone() != (True,):
        raise Stop("Revisar destino, calendario, permisos y servicios detenidos.")
    expected = {(UUID(r["uid"]), r["email"], alias, r["role"]) for alias,r in directory.items()}
    actual = set(db.execute("""SELECT u.id,u.email,p.display_name,p.role
        FROM fitquest.profiles p FULL JOIN auth.users u ON p.id=u.id
        AND p.active AND u.deleted_at IS NULL AND NOT u.is_anonymous AND u.role='authenticated'"""))
    if (actual != expected or len(actual)!=2 or sorted(row[3] for row in actual)!=["admin","participant"]
            or db.execute("SELECT count(*) FROM fitquest.season_participants").fetchone()[0]!=4
            or db.execute("SELECT count(*) FROM fitquest.meal_slots").fetchone()[0]!=10):
        raise Stop("El mapa, Auth y las participaciones deben coincidir.")


def build_candidate(db, history, tabs, accounts):
    if not db.execute("SELECT 1 FROM fitquest.migration_records WHERE source='snapshot'").fetchone():
        from psycopg import sql
        for name in set(TABLES)-set(BASE):
            if db.execute(sql.SQL("SELECT 1 FROM fitquest.{} LIMIT 1").format(sql.Identifier(name))).fetchone():
                raise Stop("Destino parcialmente ocupado.")
    facts, _, _, created = migrate(db, history, tabs, accounts)
    audit(db,tabs,accounts,facts,history)
    if not check_totals(db,history,accounts,facts):
        raise Stop("Revisar puntuaciones.")
    if migrate(db,history,tabs,accounts)[3]:
        raise Stop("La repetición produjo nuevas altas.")
    print("Ensayo restaurado. Hechos:", len(facts), "Altas:", created)
    return facts


def sync_media(bucket, root, manifest, present):
    verify_images(root,manifest)
    if not present <= {path.as_posix() for path in manifest}:
        raise Stop("Hay archivos ajenos a la copia prevista.")
    for path,checksum in manifest.items():
        uid,name = path.parts
        if path.as_posix() not in present:
            bucket.object(uid,name,data=(root/path).read_bytes())
        if sha256(bucket.object(uid,name)).digest()!=checksum:
            raise Stop("Una imagen no coincide. No se ha sobrescrito.")
    print("Imágenes privadas verificadas:",len(manifest))


def selected(directory, exclusion):
    accounts = {r["legacy"]:UUID(r["uid"]) for r in directory.values()}
    if len(accounts)!=len(directory):
        raise Stop("Mapa histórico ambiguo.")
    for wait in (5, 65, None):
        try:
            history,tabs = source(inspect_book=snapshot)
            break
        except APIError as error:
            status = error.response.status_code
            if wait is None or status not in (429, 500, 502, 503, 504):
                raise Stop(f"Lectura de Google Sheets fallida (HTTP {int(status)}).") from None
            print(f"Google Sheets HTTP {status}. Reintento de lectura en {wait} segundos.")
            time.sleep(wait)
    history,tabs = selected_history(history,tabs,accounts,exclusion)
    return history,tabs,accounts


def install(work, apply):
    work = work.resolve()
    if work.is_relative_to(ROOT) or work.exists() or not work.parent.is_dir():
        raise Stop("Selecciona una carpeta nueva fuera del repositorio en un volumen cifrado.")
    path = Path(os.environ["FQ_DIRECTORY"])
    directory = read_directory(path)
    exclusion = path.with_suffix(".excluded").read_text(encoding="ascii").strip()
    history,tabs,accounts = selected(directory,exclusion)
    active = pending(tabs,datetime.now(ZoneInfo("America/Mexico_City")))
    print("Publicaciones sin cerrar:",active)
    if apply and active:
        raise Stop("Esperar al cierre de todas las publicaciones.")
    if apply and input("Confirma 1.0 detenida, origen exportado y sin escrituras. Escribe CORTE: ")!="CORTE":
        raise Stop("Corte cancelado.")
    work.mkdir(mode=0o700)
    backup = work/"before"
    print("Conectando a PostgreSQL en modo de comprobación.")
    connection,env,ref = installation_connection()
    with connection as target:
        target.execute("SET default_transaction_read_only=on")
        print("Validando permisos, perfiles y calendario en Supabase.")
        validate_destination(target,directory)
        key = getpass("Clave secreta de Supabase (sb_secret_...) para Storage: ") if apply or inventory(target) else ""
        bucket = Bucket(ref,key)
        capture(backup,target,env,bucket)
        verify(backup)
        images = work/"images"
        manifest = prepare_images(images,history,tabs,accounts)
        verify_images(images,manifest)
        state = digest([history,tabs])
        (work/"selection.json").write_text(json.dumps([history,tabs],ensure_ascii=False),encoding="utf8")

        def stage(local):
            facts = build_candidate(local,history,tabs,accounts)
            if not apply:
                return
            if active or local.execute("SELECT count(*) FROM fitquest.challenge_instances").fetchone()[0] != len(tabs["RetosHistóricos"]):
                raise Stop("Faltan publicaciones por conciliar.")
            if digest(list(selected(directory,exclusion)[:2]))!=state:
                raise Stop("El origen ha cambiado durante la verificación.")
            target.execute("SET default_transaction_read_only=off")
            try:
                _transfer(local,target,simulate=True,require_seed=True)
                sync_media(bucket,images,manifest,{name for name,_ in inventory(target)})
                if digest(list(selected(directory,exclusion)[:2]))!=state:
                    raise Stop("El origen cambió antes del commit. Revisar archivos privados.")
                with target.transaction():
                    validate_destination(target,directory)
                    _transfer(local,target,simulate=False,require_seed=True)
                    if not check_totals(target,history,accounts,facts):
                        raise Stop("Reversión por diferencias de puntuación.")
                    if {name for name,_ in inventory(target)} != {p.as_posix() for p in manifest}:
                        raise Stop("Reversión por inventario de archivos.")
            finally:
                target.execute("SET default_transaction_read_only=on")
            print("Transacción completada. Mantener servicios detenidos hasta validar la copia final.")

        restore(backup,work/"recovered",on_restored=stage)
        if apply:
            capture(work/"after",target,env,bucket)
            def postcheck(local):
                if migrate(local,history,tabs,accounts)[3]:
                    raise Stop("Revisar repetición posterior al corte.")
                build_candidate(local,history,tabs,accounts)
            restore(work/"after",work/"final",on_restored=postcheck)
            verify_images(work/"final",manifest)
    print("Corte y restauración verificados." if apply else "Ensayo finalizado sin escrituras remotas.")


def database_diagnostic(error):
    # Nunca exponer consultas, rutas, valores ni el texto devuelto por el servidor.
    state = error.sqlstate or ""
    code = " SQLSTATE " + state if re.fullmatch("[A-Z0-9]{5}",state) else ""
    frame = error.__traceback__
    location = ""
    while frame:
        name = Path(frame.tb_frame.f_code.co_filename).stem
        if name in ("release_install","release_backup","release_cutover","release_import"):
            location = f" · {name} línea {frame.tb_lineno}"
        frame = frame.tb_next
    return f"PostgreSQL · {type(error).__name__}{code}{location}. Comprobar el destino antes de repetir."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--apply",action="store_true",help="Solo con origen congelado y corte aprobado")
    args = parser.parse_args()
    try:
        install(args.folder,args.apply)
    except (Stop, BackupError) as error:
        raise SystemExit(str(error)) from None
    except psycopg.Error as error:
        raise SystemExit(database_diagnostic(error)) from None
    except Exception as error:
        raise SystemExit("Verificación incompleta. Revisar estado antes de continuar. "+type(error).__name__) from None
