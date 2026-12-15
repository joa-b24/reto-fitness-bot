"""3D. Solo tras preparar el rol y los datos de ensayo en fitquest-dev."""
import getpass
import os
import sys
import warnings
from pathlib import Path
from tempfile import TemporaryDirectory

import psycopg

from demo_auth import ACCOUNTS, ROOT, build, client, dev_host, preview
from backend.dev_connection import connection_options, connect_dev, diagnosis
from backend.dev_storage import Storage
from backend.supabase_dev import CheckError


def connection_factory():
    ref = input("Project ID de fitquest-dev: ").strip()
    auth = client(dev_host(ref), getpass.getpass("Publishable key de desarrollo: ").strip())
    opts = connection_options(ref)
    password = getpass.getpass("Contraseña del rol fq_dev_app: ")
    if not password:
        raise ValueError()
    return auth, lambda: connect_dev(opts, password)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--extended", action="store_true", help="Módulos posteriores a 3D")
    extended = parser.parse_args().extended
    warnings.simplefilter("error", getpass.GetPassWarning)
    try:
        call, connect = connection_factory()
        with connect() as connection, TemporaryDirectory(dir=ROOT / "frontend") as temp:
            storage = Storage(connection, extended=extended)
            if extended and not connection.execute(
                "SELECT to_regprocedure('fitquest.dev_shared_goals()') IS NOT NULL"
            ).fetchone()[0]:
                sys.exit("Falta la ampliación de desarrollo.")
            folder = Path(temp)
            build(folder, ACCOUNTS, persistent=True, extended=extended, remote=extended)
            app = preview(folder, call, storage)
            if extended:
                app.config["DEMO_PHOTOS"] = Path(os.environ["LOCALAPPDATA"]) / "FitQuest" / "dev-photos"
            app.config["DEV_ORIGIN"] = "http://127.0.0.1:8083"
            print("FitQuest · fitquest-dev ·", app.config["DEV_ORIGIN"])
            app.run(host="127.0.0.1", port=8083, threaded=False, debug=False, use_reloader=False)
    except (CheckError, ValueError, EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        sys.exit("Comprueba el proyecto, la clave y el host de desarrollo.")
    except psycopg.Error as exc:
        sys.exit("fq_dev_app. " + diagnosis(exc))
