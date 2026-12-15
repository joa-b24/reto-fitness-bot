"""Entrada local de 3C. No iniciar el bot ni el servidor de producción."""
import getpass
import sys
import warnings
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import g, request
from demo import build
from isolated import ROOT, Inline, Sheet, target
from backend.api import create_app
from backend.dev_sessions import install, ORIGIN
from backend.supabase_dev import ACCOUNTS, CheckError, client, dev_host


def preview(folder, call, storage=None):
    stores = {}

    def sheet(key):
        if storage and storage.extended and key == "Fotos" and app.config.get("DEMO_PHOTOS"):
            photos = Sheet(key)
            photos.rows = [{"Usuario": g.account, "Fecha": row["fecha"], "Tipo": "progreso"}
                           for row in app.view_functions["planning.api_fotos_get"]()]
            return photos
        if storage and (key in ("Datos", "Metas") or
                        storage.extended and key in ("Leaderboard","LeaderboardTotal")):
            return storage.sheet(key)
        # El trabajador síncrono de logros abre otro contexto de aplicación.
        store = stores[request.environ["fq.account"]]
        return store.setdefault(key, Sheet(key))

    def new_store(name):
        store = {}
        store["Metas"] = Sheet("Metas")
        store["Metas"].rows.append(target(name))
        store["Leaderboard"] = Sheet("Leaderboard")
        store["Leaderboard"].values = [["Usuario", "Puntos"], *[[n, "0"] for n in ACCOUNTS]]
        return store

    app = create_app(sheet_provider=sheet, worker=Inline, build_dir=folder / "dist")
    app.extensions["response_cache"].revision = lambda: g.account_id
    if storage:
        app.config['DEV_COOKIE'] = 'fq_lab_session' if storage.extended else 'fq_db_session'
    install(app, call, storage.active if storage else None, storage.is_admin if storage else None)
    if storage:
        storage.install(app)

    @app.before_request
    def bind_store():
        if g.get("account"):
            if g.account_id not in stores:
                stores[g.account_id] = new_store(g.account)
            request.environ["fq.account"] = g.account_id

    return app


if __name__ == "__main__":
    warnings.simplefilter("error", getpass.GetPassWarning)
    try:
        host = dev_host(input("Project ID de fitquest-dev: ").strip())
        call = client(host, getpass.getpass("Publishable key de fitquest-dev: ").strip())
    except (CheckError, EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        sys.exit("Comprueba el proyecto, la clave publicable y la terminal interactiva.")
    with TemporaryDirectory(dir=ROOT / "frontend") as temp:
        folder = Path(temp)
        build(folder, ACCOUNTS)
        app = preview(folder, call)
        print("FitQuest 3C · Solo cuentas ficticias ·", ORIGIN)
        app.run(host="127.0.0.1", port=8081, threaded=False, debug=False, use_reloader=False)
