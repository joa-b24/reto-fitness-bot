"""11A/11B. Entrar únicamente desde check_sql en un clúster desechable."""
from pathlib import Path
import traceback
import sys
import psycopg
from check_history import fixture, check_totals
from scripts.prepare_release import schema
from scripts.sheets_sample import source
from scripts.release_import import migrate, snapshot, AUX


def check(port, password, live, tmp, run):
    try:
        with psycopg.connect(host="127.0.0.1", port=port, user="fixture", password=password,
                             dbname="postgres", autocommit=True) as db:
            with db.transaction(force_rollback=True):
                db.execute(schema())
            assert db.execute("SELECT to_regnamespace('fitquest')").fetchone() == (None,)
            with db.transaction():
                db.execute(schema())
            db.execute((Path(__file__).resolve().parents[1]/"release/008_preferences.sql").read_text(encoding="utf8"))
            db.execute("SET fitquest.rehearsal='on'")
            assert not db.execute("""SELECT FROM pg_class WHERE relnamespace='fitquest'::regnamespace
                AND relkind='r' AND NOT relrowsecurity""").fetchall()
            assert not db.execute("""SELECT FROM pg_roles WHERE rolname IN ('fq_app','fq_discord')
                AND (rolcanlogin OR rolbypassrls OR rolsuper)""").fetchall()
            assert db.execute("SELECT count(*) FROM fitquest.profiles").fetchone() == (0,)
            assert not db.execute("""SELECT 1 FROM pg_roles WHERE rolname IN
                ('fq_app','fq_discord','anon','authenticated') AND
                has_table_privilege(rolname,'fitquest.legacy_archive','SELECT')""").fetchone()
            if live:
                history, tabs = source(inspect_book=snapshot)
            else:
                history = fixture()
                tabs = dict(Logros=[dict(ID="L1", Nombre="Prueba", Tipo="puntos", Puntos=5)],
                            Retos=[], Recompensas=[], Castigos=[])
            names = {r[0] for r in history["Datos"]}
            ids = [row[0] for row in db.execute("SELECT id FROM auth.users ORDER BY email")]
            if "--private-map" in sys.argv:
                if not live:
                    raise ValueError("El mapa requiere --release-history")
                from backend.release import read_directory
                from uuid import UUID
                import os
                private_path = Path(os.environ["FQ_DIRECTORY"])
                directory = read_directory(private_path)
                accounts = {row["legacy"]:UUID(row["uid"]) for row in directory.values()}
                exclusion = private_path.with_suffix(".excluded")
                if exclusion.exists():
                    from scripts.release_import import selected_history
                    history, tabs = selected_history(history, tabs, accounts,
                                                     exclusion.read_text(encoding="ascii").strip())
                    names = {r[0] for r in history["Datos"]}
                    print("Selección verificada · cuentas", len(names), "· filas de Datos", len(history["Datos"]))
                if len(accounts) != len(directory) or set(accounts) != names:
                    raise ValueError("El mapa no corresponde a las cuentas históricas")
                identities = {UUID(row["uid"]):(alias,row["role"]) for alias,row in directory.items()}
                if (sum(role=="admin" for _,role in identities.values())!=1 or
                        any(role not in ("admin","participant") for _,role in identities.values())):
                    raise ValueError("Revisar los roles del mapa privado")
                ids = list(accounts.values())
                for i, uid in enumerate(ids):
                    db.execute("INSERT INTO auth.users VALUES (%s,%s)",(uid,f"map{i}@example.invalid"))
                print("Mapa privado validado solo contra el origen")
            else:
                assert 1 < len(names) <= len(ids)
                accounts = dict(zip(sorted(names), ids))
                print("Identidades sustitutas locales")
                identities = {uid:(f"alias{i}", "admin" if not i else "participant")
                              for i,uid in enumerate(accounts.values())}
            args = ("-h", "127.0.0.1", "-p", port, "-U", "fixture", "-w")
            baseline = tmp / "before.dump"
            run("pg_dump", *args, "-Fc", "-f", baseline, "postgres")
            for uid in accounts.values():
                db.execute("INSERT INTO fitquest.profiles(id,display_name,role) VALUES (%s,%s,%s)",
                           (uid,*identities[uid]))
            with db.transaction():
                db.execute((Path(__file__).resolve().parents[1]/"release/006_calendar.sql").read_text(encoding="utf8"))
            seeded_dump = tmp/"seeded.dump"
            run("pg_dump", *args, "-Fc", "-f", seeded_dump, "postgres")
            from scripts.release_install import build_candidate
            with db.transaction(force_rollback=True):
                build_candidate(db, history, tabs, accounts)
                build_candidate(db, history, tabs, accounts)
            facts, issues, counts, created = migrate(db, history, tabs, accounts)
            from scripts.release_audit import audit
            audit(db,tabs,accounts,facts,history)
            assert created == len(facts) and check_totals(db, history, accounts, facts)
            assert all(n == len(tabs[key]) for key, n in counts.items())
            _, _, repeated, added = migrate(db, history, tabs, accounts)
            assert added == sum(repeated.values()) == 0
            try:
                migrate(db, history, dict(tabs, drift=True), accounts)
            except ValueError as error:
                assert str(error) == "Cambio de origen o mapa"
            else:
                raise AssertionError("Cambio de origen aceptado")
            with db.transaction():
                db.execute("SET LOCAL ROLE fq_app")
                assert not db.execute("SELECT FROM fitquest.daily_logs").fetchall()
                db.execute("SELECT set_config('fitquest.uid',%s,true)", (str(ids[0]),))
                assert db.execute("SELECT id FROM fitquest.profiles").fetchall() == [(ids[0],)]
                assert not db.execute("SELECT FROM fitquest.daily_logs WHERE profile_id<>%s", (ids[0],)).fetchall()
            with db.transaction(force_rollback=True):
                db.execute("UPDATE fitquest.achievements SET title=title||'!'")
                try:
                    migrate(db, history, tabs, accounts)
                except ValueError as error:
                    assert str(error) == "Diferencias auxiliares de destino"
                else:
                    raise AssertionError("Corrupción auxiliar no detectada")
            if live and "--media" in sys.argv:
                from scripts.release_media import prepare_images, verify_images
                from shutil import copytree
                manifest = prepare_images(tmp/"images", history, tabs, accounts)
                copytree(tmp/"images",tmp/"restore_images")
                verify_images(tmp/"restore_images",manifest)
                print("Imágenes verificadas y restauradas",len(manifest))
            from scripts.release_cutover import transfer
            for seeded, archive in ((False,baseline),(True,seeded_dump)):
                target_name = "seeded_test" if seeded else "cutover_test"
                run("createdb", *args, target_name)
                run("pg_restore", *args, "-e", "-1", "-d", target_name, archive)
                with psycopg.connect(host="127.0.0.1",port=port,user="fixture",password=password,
                                     dbname=target_name,autocommit=True) as target:
                    target.execute("SET fitquest.rehearsal='on'")
                    if seeded:
                        with target.transaction(force_rollback=True):
                            target.execute("UPDATE fitquest.meal_slots SET label='conflicto'")
                            try:
                                transfer(db,target,simulate=True)
                            except ValueError as exc:
                                assert str(exc)=="Contenido de destino distinto"
                            else:
                                raise AssertionError("Se aceptó un calendario modificado")
                    assert transfer(db,target,simulate=True)
                    assert target.execute("SELECT count(*) FROM fitquest.profiles").fetchone()[0] == (len(accounts) if seeded else 0)
                    assert not target.execute("SELECT FROM fitquest.daily_logs").fetchall()
                    assert transfer(db,target,simulate=False)
                    assert not transfer(db,target,simulate=False)
                    assert check_totals(target,history,accounts,facts)
                    print("Corte aislado, rollback y repetición verificados", "con calendario" if seeded else "sin perfiles")
            dump = tmp / "release.dump"
            run("pg_dump", *args, "-Fc", "-f", dump, "postgres")
            run("createdb", *args, "restore_test")
            run("pg_restore", *args, "-e", "-1", "-d", "restore_test", dump)
            with psycopg.connect(host="127.0.0.1", port=port, user="fixture", password=password,
                                 dbname="restore_test", autocommit=True) as restored:
                restored.execute("SET fitquest.rehearsal='on'")
                _, _, repeated, added = migrate(restored, history, tabs, accounts)
                assert added == sum(repeated.values()) == 0 and check_totals(restored, history, accounts, facts)
                audit(restored,tabs,accounts,facts,history)
                print("Restauración comprobada")
            if not live:
                with db.transaction(force_rollback=True):
                    points = db.execute("SELECT * FROM fitquest.point_events ORDER BY id").fetchall()
                    before = db.execute("SELECT count(*) FROM fitquest.user_achievements").fetchone()
                    db.execute((Path(__file__).resolve().parents[1]/"release/009_restart_achievements.sql").read_text(encoding="utf8"))
                    assert before == db.execute("SELECT count(*) FROM fitquest.achievement_archive").fetchone()
                    assert db.execute("SELECT count(*) FROM fitquest.user_achievements").fetchone()==(0,)
                    assert db.execute("SELECT * FROM fitquest.point_events ORDER BY id").fetchall()==points
                    assert not db.execute("SELECT has_table_privilege('fq_app','fitquest.achievement_archive','SELECT')").fetchone()[0]
                web(db, port, ids)
            print("Rollback, RLS, repetición y rechazo de cambios OK", len(accounts), created, counts, dict(issues))
            print("Inventario auxiliar", {key: len(tabs[key]) for key in AUX if key in tabs})
            if live:
                unresolved = db.execute("SELECT count(*) FROM fitquest.legacy_archive WHERE source='checkpoint'").fetchone()[0]
                pending = len(tabs["RetosHistóricos"]) - db.execute("SELECT count(*) FROM fitquest.challenge_instances").fetchone()[0]
                print("Revisión antes del corte · hitos aislados",unresolved,"· publicaciones sin cerrar",pending,
                      "· mapa privado presente", "--private-map" in sys.argv,
                      "· archivos probados","--media" in sys.argv)
                print("Simulación local. No autoriza activar servicios.")
    except Exception as error:
        if not live:
            raise
        print(type(error).__name__, [(Path(f.filename).name, f.lineno) for f in traceback.extract_tb(error.__traceback__)])
        raise SystemExit(1) from None


def web(db, port, ids):
    from backend.release import application
    from psycopg import sql
    from tempfile import TemporaryDirectory
    from secrets import token_hex
    password = token_hex(24)
    db.execute(sql.SQL("ALTER ROLE fq_app LOGIN PASSWORD {}").format(sql.Literal(password)))
    directory = {f"alias{i}":dict(uid=str(uid), email=f"alias{i}@example.invalid")
                 for i,uid in enumerate(ids[:2])}

    code = token_hex(8) if "--preview" in sys.argv else "fixture"

    def auth(path, token=None, body=None):
        if path == "verify":
            assert body == dict(type="recovery",token_hash="a"*56)
            body = {"email":directory["alias1"]["email"]}
        if path == "user" and body is None:
            return dict(id=directory[token]["uid"],role="authenticated",email=directory[token]["email"],email_confirmed_at=True)
        if path == "user" and body is not None:
            assert token == "alias1" and len(body["password"]) >= 12
            return {}
        if path == "token?grant_type=password" and body["password"] != code:
            from backend.supabase_dev import CheckError
            raise CheckError("Acceso inválido",401)
        if path.startswith("logout"):
            return {}
        name = body.get("refresh_token") or body["email"].split("@")[0]
        row = directory[name]
        return dict(user=dict(id=row["uid"], role="authenticated", email=row["email"],
                              email_confirmed_at=True), expires_in=7200, access_token=name, refresh_token=name)

    def connect():
        return psycopg.connect(host="127.0.0.1", port=port, user="fq_app", password=password,
                               dbname="postgres", autocommit=True)

    origin = "https://local.invalid"
    with TemporaryDirectory() as photos:
        app = application(origin, directory, photos, auth, connect)
        app.testing = True
        from scripts.check_deployment import smoke
        smoke(app,origin)
        from psycopg_pool import ConnectionPool
        with ConnectionPool(kwargs=dict(host="127.0.0.1",port=port,user="fq_app",password=password,
                                        dbname="postgres",autocommit=True),min_size=1,max_size=1,
                            check=ConnectionPool.check_connection) as pool:
            shared=application(origin,directory,photos,auth,pool.getconn,release_connection=pool.putconn)
            smoke(shared,origin)
            for alias in ("alias0","alias1","alias0"):
                session=shared.test_client()
                assert session.post("/api/auth/login",base_url=origin,headers={"Origin":origin},
                                    json=dict(account=alias,password=code)).status_code==200
                assert session.get("/api/profile",base_url=origin).json["display_name"]==alias
                with pool.connection() as clean:
                    assert clean.execute("SELECT id FROM fitquest.profiles").fetchall()==[]
        c = app.test_client()
        if "--browser" in sys.argv and "--preview" not in sys.argv:
            browser(application(origin, directory, photos, auth, connect),Path(photos))

        def get(path):
            return c.get(path, base_url=origin)

        def post(path, **data):
            return c.post("/api/auth/"+path, base_url=origin, headers={"Origin":origin}, json=data)

        assert get("/").headers["Referrer-Policy"]=="no-referrer"
        assert get("/healthz").status_code == get("/").status_code == 200
        assert get("/api/profile").status_code == 401
        assert post("login", account="demo1", password=code).status_code == 400
        response = post("login", account="alias1", password=code)
        assert response.status_code == 200 and len(response.json["users"]) == 1
        assert all(flag in response.headers["Set-Cookie"] for flag in ("Secure;", "HttpOnly", "SameSite=Strict"))
        assert get("/api/profile?user=alias0").status_code == 403
        for route in ("auth/session","profile","agenda","goals","competition","checkpoints","habit-settings",
                      "vision","logros-usuario","retos","hard75","fotos","nutrition?day=2026-01-02"):
            result = get("/api/"+route)
            assert result.status_code == 200, (route,result.status_code)
        assert result.json["targets"] == {} and len(result.json["slots"]) == 5
        from datetime import datetime
        from zoneinfo import ZoneInfo
        day = datetime.now(ZoneInfo("America/Mexico_City")).date().isoformat()
        def option(key, **payload):
            return c.post("/api/options/"+key,base_url=origin,headers={"Origin":origin},json=payload)
        assert get("/api/options/admin").status_code==403
        assert option("hard75",user="alias1",start=day,active=True,calorias=2000,proteina=100).status_code==200
        assert get("/api/hard75").json["config"]["activo"]
        assert option("hard75",user="alias1",start=day,active=False).status_code==200
        assert not get("/api/hard75").json["config"]["activo"]
        assert get("/api/diary?compact=1&day="+day).json["history"]==[]
        assert get("/api/options/health").status_code==200
        plan=option("timeline",user="alias1",action="create",name="Nuevo")
        assert plan.status_code==200 and plan.json["active"]
        assert get("/api/competition").json["timeline"]["name"]=="Nuevo"
        ranges = dict.fromkeys(("energy","protein","carbs","fat"), [1,2])
        saved = c.post("/api/nutrition",base_url=origin,headers={"Origin":origin},
                       json=dict(user="alias1",day=day,action="targets",**ranges))
        assert saved.json["targets"] == ranges
        from io import BytesIO
        from PIL import Image
        buf = BytesIO()
        Image.new("RGB",(256,256)).save(buf,format="PNG",compress_level=0)
        photo = "/api/progress-photo/"+day
        assert len(buf.getvalue())>65536
        assert c.post(photo, base_url=origin, data=buf.getvalue(),
                      headers={"Origin":origin,"X-FitQuest-Account":"alias1"}).status_code == 200
        url = get("/api/fotos").json[0]["url"]
        assert get(url).status_code == 200 and get(url).mimetype == "image/webp"
        from scripts.release_media import prepare_images, verify_images
        from psycopg.types.json import Jsonb
        from scripts.history_rehearsal import digest
        entries = [["owner","2026-01-01",1,ref,"",""] for ref in ("first","second")]
        images = {"Visión":[{"Usuario":"owner","URL":"tile"}]}
        root = Path(photos)/"archived"
        manifest = prepare_images(root,{"Fotos":entries},images,{"owner":ids[1]},lambda _:buf.getvalue())
        assert len(manifest)==3
        verify_images(root,manifest)
        for path in manifest:
            (root/path).rename(Path(photos)/path)
        db.execute("INSERT INTO fitquest.vision_items(profile_id,kind,content) VALUES (%s,'imagen',%s)",
                   (ids[1],Jsonb({"tipo":"imagen","reference":digest("tile")})))
        archived = get("/api/fotos").json
        assert len(archived)==3 and all(get(row["url"]).status_code==200 for row in archived)
        tile_url = get("/api/vision").json[0]["url"]
        assert get(tile_url).status_code==200
        assert get(url+"&asset=invalid").status_code==404
        assert post("logout").status_code == 200 and get("/api/auth/session").status_code == 401
        admin = post("login", account="alias0", password=code).json
        assert admin["canSwitch"] and len(admin["users"]) == 2
        assert get(tile_url).status_code == 403
        assert get(url).status_code == 403 and not get("/api/fotos").json
        assert get("/api/discord").json["available"]
        catalog=get("/api/options/admin").json
        assert len(catalog["jobs"])==3
        first=catalog["jobs"][0]
        assert option("admin",user="alias0",action="schedule",**first).status_code==200
        assert option("admin",user="alias0",action="schedule",**first).status_code==409
        assert option("admin",user="alias0",**catalog["items"][0]).status_code==200
        check_bucket(db, directory, origin, auth, connect, code, day, buf.getvalue())
        print("Origen HTTPS, acceso, sesión, API, fotos, cierre y administración OK")
        if "--preview" in sys.argv:
            app = application(origin,directory,photos,auth,connect)
            from werkzeug.serving import make_server, WSGIRequestHandler

            class Quiet(WSGIRequestHandler):
                def log(self, *args):
                    pass

            app.testing = False
            app.config["DEV_ORIGIN"] = "http://127.0.0.1:8084"
            print("Vista previa local sin Supabase · solo datos ficticios · Ctrl+C para salir")
            print(app.config["DEV_ORIGIN"], "· alias0 (admin) o alias1 · código temporal", code)
            with make_server("127.0.0.1",8084,app,request_handler=Quiet) as server:
                server.serve_forever()


def browser(app, tmp):
    import os
    import shutil
    import subprocess
    import threading
    from flask import request
    from werkzeug.serving import make_server, WSGIRequestHandler

    class Quiet(WSGIRequestHandler):
        def log(self, *args):
            pass

    # El umbral y el rol se prueban en check_bucket. Aquí se prueba la presentación.
    app.view_functions["storage_status"] = lambda: {"warning": True}
    static = tmp/"client"
    shutil.copytree(app.config["REACT_BUILD"], static)
    app.config["REACT_BUILD"] = static
    hook = "/assets/smoke.js"
    index = static/"index.html"
    index.write_text(index.read_text(encoding="utf8").replace("</body>", f'<script src="{hook}"></script></body>'),
                     encoding="utf8")
    shutil.copyfile(Path(__file__).with_name("release_browser.js"), static/hook[1:])
    failures = []

    @app.after_request
    def inspect(response):
        if request.path.startswith("/api/") and response.status_code >= 400 and request.path != "/api/auth/session":
            failures.append((request.path,response.status_code))
        return response

    server = make_server("127.0.0.1",0,app,request_handler=Quiet)
    app.config["DEV_ORIGIN"] = f"http://127.0.0.1:{server.server_port}"
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        chrome = Path(os.environ["ProgramFiles"])/"Google/Chrome/Application/chrome.exe"
        result = subprocess.run([chrome,"--headless","--no-first-run","--disable-background-networking",
            "--disable-sync","--disable-extensions","--disable-gpu","--window-size=1366,860",
            "--user-data-dir="+str(tmp/"browser"),"--virtual-time-budget=52000","--dump-dom",
            app.config["DEV_ORIGIN"]+"/#fq=recovery&token_hash="+"a"*56],capture_output=True,timeout=75,check=True)
        assert not failures, failures
        stage = result.stdout.split(b'data-step="')[-1].split(b'"')[0][:25]
        assert b'RELEASE_PASS' in result.stdout, stage
        print("Navegador de producción OK")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

def check_bucket(db, directory, origin, auth, connect, code, day, raw):
    from backend.photo_bucket import Bucket
    from backend.release import application
    from unittest.mock import patch
    root = Path(__file__).resolve().parents[1]
    db.execute((root/"tests/sql/media_fixture.sql").read_text(encoding="utf8"))
    db.execute((root/"release/007_storage.sql").read_text(encoding="utf8"))
    uid, other = (directory[n]["uid"] for n in ("alias1", "alias0"))
    name = f"{uid}/{day}.webp"
    with db.transaction():
        db.execute("SET LOCAL ROLE authenticated")
        db.execute("SELECT set_config('fixture.uid',%s,true)",(uid,))
        db.execute("INSERT INTO storage.objects(bucket_id,name,metadata) VALUES ('fitquest-media',%s,'{}')",(name,))
        assert db.execute("SELECT count(*) FROM storage.objects").fetchone()[0] == 1
        db.execute("SELECT set_config('fixture.uid',%s,true)",(other,))
        assert db.execute("SELECT count(*) FROM storage.objects").fetchone()[0] == 0
        try:
            with db.transaction():
                db.execute("INSERT INTO storage.objects(bucket_id,name,metadata) VALUES ('fitquest-media',%s,'{}')",(name.replace(day,"2025-01-01"),))
        except psycopg.errors.InsufficientPrivilege:
            pass
        else:
            raise AssertionError("Storage permitió escritura ajena")
    db.execute("""UPDATE storage.objects SET metadata=jsonb_build_object('size',900)""")
    bucket = Bucket("a"*20, "fixture", 1000)
    app = application(origin, directory, bucket, auth, connect)
    app.testing = True
    store = {}
    def request(method, path, token, body=None):
        assert token == "alias1"
        if "list/" in path:
            assert body["prefix"] == uid+"/"
            return [{"name":key.split("/")[-1]} for key in store]
        assert path.endswith("/"+name)
        if method == "POST":
            store[name] = body
            return {}
        return store[name]
    with patch.object(bucket,"request",request):
        for alias in ("alias1","alias0"):
            c = app.test_client()
            headers = {"Origin":origin,"X-FitQuest-Account":alias}
            assert c.post("/api/auth/login",base_url=origin,headers=headers,
                          json=dict(account=alias,password=code)).status_code == 200
            assert c.get("/api/storage-status",base_url=origin).json == {"warning":alias=="alias0"}
            if alias == "alias1":
                url = "/api/progress-photo/"+day
                for status in (200,409):
                    assert c.post(url,base_url=origin,headers=headers,data=raw).status_code == status
                link = c.get("/api/fotos",base_url=origin).json[0]["url"]
                assert c.get(link,base_url=origin).data == store[name]
    from scripts.release_backup import capture, restore, environment
    from tempfile import TemporaryDirectory
    env = environment()
    env.update(PGUSER="fixture",PGPASSWORD=db.info.password,PGHOST="127.0.0.1",
               PGPORT=str(db.info.port),PGDATABASE="postgres")
    with TemporaryDirectory() as tmp, patch.object(bucket, "object", return_value=store[name]):
        command_args = ("-h","127.0.0.1","-p",env["PGPORT"],"-U","fixture","-w")
        from scripts.release_backup import command
        command(env,"createdb",*command_args,"empty_destination")
        with psycopg.connect(host="127.0.0.1",port=db.info.port,user="fixture",
                             password=db.info.password,dbname="empty_destination",autocommit=True) as empty:
            empty.execute("CREATE SCHEMA auth; CREATE TABLE auth.users(id uuid)")
            empty.execute("CREATE ROLE postgres NOLOGIN; CREATE ROLE supabase_admin NOLOGIN; CREATE ROLE service_role NOLOGIN")
            empty.execute("GRANT USAGE ON SCHEMA public TO postgres, anon, authenticated, service_role")
            empty.execute("ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT SELECT ON TABLES TO service_role")
            empty.execute("ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT EXECUTE ON FUNCTIONS TO authenticated")
            empty.execute("CREATE SCHEMA storage; CREATE TABLE storage.objects(bucket_id text,name text,version text)")
            baseline = Path(tmp)/"baseline"
            capture(baseline,empty,dict(env,PGDATABASE="empty_destination"),bucket)
            restore(baseline,Path(tmp)/"initial")
        source = Path(tmp)/"backup"
        capture(source,db,env,bucket)
        restore(source,Path(tmp)/"recovered")
        assert (Path(tmp)/"recovered"/name).read_bytes() == store[name]
    print("Storage privado, separación, WebP y aviso de administración OK")
