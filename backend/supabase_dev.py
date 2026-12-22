"""Cliente HTTPS restringido al proyecto de ensayo."""
import hashlib
import json
import re
from http.client import HTTPSConnection, HTTPException


DEV_HASH = "669504c5bc37fcd533603a4bb789ee360d8c21ad976d81608ea356757a14bd5b"
ACCOUNTS = ("admin", "demo1", "demo2", "demo3")


class CheckError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def dev_host(ref):
    if not re.fullmatch("[a-z]{20}", ref) or hashlib.sha256(ref.encode()).hexdigest() != DEV_HASH:
        raise CheckError("El proyecto no coincide con fitquest-dev.")
    return ref + ".supabase.co"


def client(host, key):
    if not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", key):
        raise CheckError("Usa solo la clave publicable de desarrollo.")

    def call(path, token=None, body=None):
        headers = {"apikey": key, "Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        # HTTPSConnection valida el certificado y no sigue redirecciones.
        conn = HTTPSConnection(host, timeout=15)
        try:
            method = ("PUT" if body is not None else "GET") if path == "user" else "POST"
            conn.request(method, "/auth/v1/" + path,
                         None if body is None else json.dumps(body), headers)
            response = conn.getresponse()
            if not 200 <= response.status < 300:
                raise CheckError(f"{path}: HTTP {response.status}", response.status)
            if path.startswith("logout"):
                return {}
            data = json.loads(response.read())
            if not isinstance(data, dict):
                raise CheckError("Respuesta Auth inesperada.")
            return data
        except (OSError, HTTPException, ValueError) as exc:
            raise CheckError(f"{path}: {type(exc).__name__}") from None
        finally:
            conn.close()

    return call
