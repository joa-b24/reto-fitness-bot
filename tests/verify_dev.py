"""Ensayo 3D interactivo. Deja un registro ficticio en demo1."""
import getpass
import sys
import warnings

from demo_db import ROOT, Storage, connection_factory, diagnosis, preview
from demo_auth import ORIGIN
from backend.supabase_dev import CheckError
import psycopg


class Failure(Exception):
    pass


def require(ok, phase):
    if not ok:
        raise Failure(phase)


def verify(auth, connect, passwords):
    for phase, name in enumerate(("demo2", "demo1", "demo1", "demo2")):
        with connect() as db:
            app = preview(ROOT, auth, Storage(db))
            c = app.test_client()

            def post(path, data):
                return c.post("/api/" + path, base_url=ORIGIN,
                              headers={"Origin": ORIGIN}, json=data)

            def latest():
                response = c.get("/api/latest", base_url=ORIGIN)
                require(response.status_code == 200, "lectura")
                return response.get_json()

            def save(value, day="2026-01-01"):
                return post("registro", {"user": "demo1", "fecha": day,
                            "entries": [{"habito": "pasos", "valor": value}]})

            require(post("auth/login", {"account": name, "password": passwords[name]}).status_code
                    == 200, "inicio de sesión " + name)
            try:
                if phase < 2:
                    require(latest() == [], "se requiere historial vacío en " + name)
                if phase == 1:
                    require(save(10, "2999-01-01").status_code == 400, "fecha futura")
                    for value, points in ((10, 8), (10, 8), (3, -8)):
                        r = save(value)
                        require(r.status_code == 200 and
                                r.json["results"][0]["puntos"] == points, "puntuación")
                elif phase == 2:
                    rows = latest()
                    require(len(rows) == 1 and rows[0]["Hábito"] == "Pasos"
                            and rows[0]["Puntos"] == -8, "persistencia tras reconexión")
                elif phase == 3:
                    require(latest() == [] and save(10).status_code == 403, "aislamiento")
            finally:
                closed = post("auth/logout", {})
                if not closed.is_json or not closed.json.get("remote"):
                    print("Aviso: cierre remoto sin confirmar.")
            print(f"{phase+1}/4 OK")


if __name__ == "__main__":
    warnings.simplefilter("error", getpass.GetPassWarning)
    try:
        auth, connect = connection_factory()
        passwords = {name: getpass.getpass(f"Contraseña de Auth de {name}: ")
                     for name in ("demo1", "demo2")}
        verify(auth, connect, passwords)
        print("3D OK · Auth, registro, edición, reconexión y aislamiento.")
    except Failure as exc:
        sys.exit(f"Ensayo detenido · {exc}. Revisa el estado antes de repetir.")
    except psycopg.Error as exc:
        sys.exit(diagnosis(exc))
    except (CheckError, ValueError, EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        sys.exit("Comprueba la configuración y usa una terminal privada.")
