"""Genera un enlace privado sin SMTP. Ejecutar solo en la terminal de administración."""
import argparse
from getpass import getpass
from hashlib import sha256
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from uuid import UUID

from backend.release import read_directory
from backend.supabase_dev import DEV_HASH


class AuthRejected(RuntimeError):
    pass


def admin_request(ref, key, email, kind):
    if (not re.fullmatch("[a-z]{20}", ref) or sha256(ref.encode()).hexdigest() == DEV_HASH
            or not re.fullmatch(r"sb_secret_[A-Za-z0-9_-]+", key)
            or not re.fullmatch(r"[^@\s]+@[^@\s]+", email)):
        raise ValueError("Revisar configuración")
    if kind == "prepare":
        endpoint, data = "users", {"email": email, "email_confirm": False}
    elif kind in ("invite", "recovery"):
        endpoint, data = "generate_link", {"type": kind, "email": email}
    else:
        raise ValueError("Operación desconocida")
    conn = HTTPSConnection(ref+".supabase.co", timeout=15)
    try:
        conn.request("POST", "/auth/v1/admin/"+endpoint, json.dumps(data),
                     {"apikey": key, "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status not in (200, 201):
            raise AuthRejected(f"Auth respondió HTTP {response.status}. Revisa Users antes de repetir.")
        return json.loads(response.read())
    finally:
        conn.close()


def generate(ref, origin, key, email, uid=None):
    if not re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+", origin):
        raise ValueError("Revisar origen")
    kind = "invite" if uid is None else "recovery"
    result = admin_request(ref, key, email, kind)
    proof = result.get("hashed_token")
    if (result.get("verification_type") != kind or result.get("email") != email
            or not isinstance(proof, str) or not re.fullmatch("[a-zA-Z0-9_-]{32,256}", proof)
            or (uid is not None and UUID(result["id"]) != UUID(uid))):
        raise ValueError("Respuesta inesperada")
    return f"{origin}/#fq={kind}&token_hash={proof}"


def read_email():
    email = getpass("Correo de la nueva cuenta: ").strip().lower()
    if getpass("Repite el correo: ").strip().lower() != email:
        raise SystemExit("Los correos no coinciden.")
    return email


def prepare(ref):
    if input("Comprueba en fitquest el Project ID y repítelo: ").strip() != ref:
        raise SystemExit("El proyecto no coincide.")
    key = getpass("Clave secreta de Supabase de producción (solo local): ").strip()
    while True:
        email = read_email()
        result = admin_request(ref, key, email, "prepare")
        if result.get("email") != email or result.get("email_confirmed_at"):
            raise SystemExit("Revisa el estado de la cuenta en Authentication → Users.")
        UUID(result["id"])
        print("Cuenta pendiente de activación. Sin envío de correo.")
        if input("¿Preparar otra cuenta? Escribe SI para continuar: ").strip().upper() != "SI":
            return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", action="store_true", help="Crear cuentas sin confirmar ni enviar enlaces.")
    mode.add_argument("--invite", action="store_true", help="Generar enlace de activación para la web 2.0.")
    args = parser.parse_args()
    if not sys.stdin.isatty() or sys.platform != "win32":
        raise SystemExit("Usa una terminal interactiva privada de Windows.")
    ref = os.environ.get("FQ_REF") or input("Referencia de fitquest: ").strip()
    if args.prepare:
        return prepare(ref)
    origin = (os.environ.get("FQ_ORIGIN") or input("Dirección HTTPS de FitQuest 2.0: ")).strip().rstrip("/")
    print("Comprueba la dirección de la aplicación desplegada:", origin)
    if input("¿Es la web de FitQuest 2.0? Escribe SI: ").strip() != "SI":
        return
    if args.invite:
        email = read_email()
        uid = None
    else:
        path = os.environ.get("FQ_DIRECTORY") or input("Ruta del directorio JSON privado: ").strip()
        accounts = read_directory(Path(path))
        alias = input("Alias de la cuenta que recuperará el acceso: ").strip().lower()
        if alias not in accounts:
            raise SystemExit("Alias ausente del directorio privado.")
        email, uid = accounts[alias]["email"], accounts[alias]["uid"]
    key = getpass("Clave secreta de Supabase de producción (solo local): ").strip()
    link = generate(ref, origin, key, email, uid)
    # El enlace nunca se incluye en los argumentos del proceso ni en la salida.
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                    "Set-Clipboard -Value ([Console]::In.ReadToEnd()) -ErrorAction Stop"],
                   input=link.encode("ascii"), capture_output=True, check=True, timeout=15)
    print("Enlace copiado. Compártelo solo con la titular verificada y limpia el portapapeles.")


if __name__ == "__main__":
    try:
        main()
    except AuthRejected as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit("Operación incompleta. Comprueba Users antes de repetir. "
                         + type(error).__name__) from None
