"""Ensayo manual de Auth exclusivo de fitquest-dev. Sin acceso a datos de la app."""
import getpass
import sys
import warnings
from pathlib import Path
from uuid import UUID

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.supabase_dev import ACCOUNTS, CheckError, client, dev_host


def check_account(call, name, password, seen):
    if name not in ACCOUNTS or not password:
        raise CheckError("Cuenta de ensayo o contraseña vacía no válida.")
    email = name + "@fitquest.example"
    session = call("token?grant_type=password", body={"email": email, "password": password})
    token = session.get("access_token")
    if not isinstance(token, str) or not token:
        raise CheckError("No se recibió una sesión.")
    try:
        user = call("user", token)
        try:
            uid = UUID(user["id"])
        except (KeyError, ValueError, AttributeError, TypeError):
            raise CheckError("Identidad inválida.") from None
        if (uid in seen or user.get("email") != email or user.get("role") != "authenticated"
                or not isinstance(session.get("user"), dict)
                or session["user"].get("id") != user["id"]):
            raise CheckError("Sesión duplicada o identidad inesperada.")
    finally:
        call("logout?scope=local", token)
    seen.add(uid)


def main():
    if not sys.stdin.isatty():
        raise CheckError("Ejecuta la prueba en una terminal interactiva.")
    warnings.simplefilter("error", getpass.GetPassWarning)
    host = dev_host(input("Project ID de fitquest-dev: ").strip())
    call = client(host, getpass.getpass("Publishable key de fitquest-dev: ").strip())
    seen = set()
    for name in ACCOUNTS:
        check_account(call, name, getpass.getpass(f"Contraseña de {name}@fitquest.example: "), seen)
        print(f"{name} OK · identidad verificada y cierre local aceptado")
    print("4/4 OK · Supabase Auth")


if __name__ == "__main__":
    try:
        main()
    except CheckError as exc:
        sys.exit(f"Prueba detenida: {exc}")
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        sys.exit("Entrada cancelada o terminal sin modo oculto.")
