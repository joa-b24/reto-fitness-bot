"""Prueba de navegador con Chrome local, clúster y perfil temporales."""
from pathlib import Path
import os
import secrets
import sys
import subprocess
import threading
import time
from tempfile import TemporaryDirectory

from werkzeug.serving import make_server

from demo_local import ROOT, ACCOUNTS, OfflineAuth, Storage, cluster, build, preview


def main():
    chrome = Path(os.environ["ProgramFiles"])/"Google/Chrome/Application/chrome.exe"
    with TemporaryDirectory() as base, TemporaryDirectory(dir=ROOT/"frontend") as tmp:
        folder = Path(tmp)
        base = Path(base)
        password = secrets.token_hex(18)
        build(folder, ACCOUNTS, persistent=True, extended=True, remote="--remote-ui" in sys.argv)
        page = folder/"dist/index.html"
        page.write_text(page.read_text(encoding="utf8").replace("</body>",
            '<script src="/assets/browser-check.js"></script></body>'),encoding="utf8")
        auth = OfflineAuth()
        (folder/"dist/assets/browser-check.js").write_text(
            (ROOT/"tests/lab_browser.js").read_text(encoding="utf8").replace("BROWSER_FIXTURE",auth.codes["demo1"]).replace("BROWSER_ADMIN",auth.codes["admin"]),
            encoding="utf8")
        with cluster(base/"pg",password) as db:
            from check_storage import fixture_id
            from backend.services.competition import award
            from datetime import date
            with db.transaction():
                db.execute("SELECT set_config('fitquest.uid', %s,true)", (str(fixture_id(2)),))
                award(db,fixture_id(2),date(2026,2,1),"fixture","review",3)
            app = preview(folder,auth,Storage(db,extended=True))
            app.config["DEMO_PHOTOS"] = base / "photos"
            from flask import request
            leaked = []
            @app.before_request
            def inspect_urls():
                if "user=" in request.query_string.decode() or request.path.startswith("/api/user"):
                    leaked.append(request.endpoint)

            server = make_server("127.0.0.1",0,app)
            app.config["DEV_ORIGIN"] = f"http://127.0.0.1:{server.server_port}"
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                size = "420,880" if "--narrow" in sys.argv else "1366,860"
                result = subprocess.run([chrome,"--window-size="+size,"--headless","--no-first-run","--disable-background-networking",
                    "--disable-sync","--disable-extensions","--disable-gpu","--user-data-dir="+str(base/"browser"),
                    "--virtual-time-budget=69500","--dump-dom",app.config["DEV_ORIGIN"]],capture_output=True,timeout=60)
                assert not leaked, leaked
                if b"LAB_PASS" not in result.stdout:
                    stage = result.stdout.split(b'data-step="')[-1].split(b'"')[0][:3]
                    raise AssertionError(f"Revisar recorrido de navegador en paso {stage!r}")
            finally:
                server.shutdown()
                thread.join()
                server.server_close()
                time.sleep(1)
        with cluster(base/"pg",password) as db, db.transaction():
            from check_storage import fixture_id
            db.execute("SELECT set_config('fitquest.uid', %s,true)", (str(fixture_id(2)),))
            assert db.execute("SELECT value FROM fitquest.habit_entries WHERE habit='duolingo'").fetchone()==(8,)
            assert db.execute("SELECT value FROM fitquest.habit_entries WHERE habit='pasos'").fetchone()==(150,)
            assert db.execute("SELECT count(*) FROM fitquest.habit_entries WHERE habit='agua' "
                              "AND value='5'::jsonb").fetchone()==(1,)
            assert db.execute("SELECT count(*) FROM fitquest.workout_sessions WHERE planned_id IS NOT NULL AND minutes=53 AND outdoors AND metrics->>'km'='2.5'").fetchone()==(1,)
            assert db.execute("SELECT count(*) FROM fitquest.workout_sessions WHERE planned_id IS NULL AND minutes=31 AND NOT outdoors").fetchone()==(1,)
            assert db.execute("SELECT count(*) FROM fitquest.meal_entries WHERE consumed").fetchone()==(2,)
            assert db.execute("SELECT details->'extra' FROM fitquest.daily_logs WHERE details ? 'extra'").fetchone()==(
                dict(energy=40,protein=5),)
            assert db.execute("SELECT details->'body' FROM fitquest.daily_logs WHERE details ? 'body'").fetchone()==(
                dict(bone=2.5,obesity="Prueba"),)
            assert db.execute("SELECT count(*) FROM fitquest.habit_entries WHERE habit='calidad_sueño'").fetchone()==(0,)
            values = db.execute("SELECT details->'custom' FROM fitquest.daily_logs WHERE details ? 'custom'").fetchone()
            assert list(values[0].values())==[["Opción A"]]
            assert db.execute("SELECT count(*) FROM fitquest.planned_meals").fetchone()==(1,)
            assert db.execute("SELECT value FROM fitquest.goal_entries").fetchone()==(20,)
        print("Navegador y reinicio de PostgreSQL OK")


if __name__ == "__main__":
    main()
