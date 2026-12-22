"""API de objetos privados. La sesión activa aporta el JWT de cada operación."""
from http.client import HTTPSConnection, HTTPException
import json
import re
from uuid import UUID

BUCKET = "fitquest-media"
NAME = re.compile(r"(?:[0-9]{4}-[0-9]{2}-[0-9]{2}(?:_[a-f0-9]{64})?|vision_[a-f0-9]{64})\.webp")


class Unavailable(Exception):
    pass


class Bucket:
    def __init__(self, ref, key, capacity=1_000_000_000):
        if not re.fullmatch("[a-z]{20}", ref) or capacity <= 0:
            raise ValueError("Revisar destino o cuota")
        self.host = ref + ".supabase.co"
        self.key = key
        self.capacity = capacity

    def request(self, method, path, token=None, body=None):
        headers = {"apikey": self.key}
        if token:
            headers["Authorization"] = "Bearer " + token
        if isinstance(body, bytes):
            headers.update({"Content-Type": "image/webp", "x-upsert": "false"})
        elif body is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(body).encode()
        conn = HTTPSConnection(self.host, timeout=12)
        try:
            conn.request(method, "/storage/v1/" + path, body, headers)
            response = conn.getresponse()
            raw = response.read(1_000_001)
            if len(raw) > 1_000_000:
                raise Unavailable()
            if response.status not in (200, 201):
                try:
                    error = json.loads(raw)
                except ValueError:
                    error = {}
                code = error.get("error") if isinstance(error, dict) else None
                if isinstance(error, dict) and error.get("code"):
                    code = error["code"]
                if response.status == 409 or code in ("Duplicate", "ResourceAlreadyExists", "KeyAlreadyExists"):
                    raise FileExistsError()
                if response.status == 404 or code in ("NotFound", "NoSuchKey"):
                    raise FileNotFoundError()
                raise Unavailable()
            if path.startswith("object/authenticated/"):
                if len(raw) > 200_000 or raw[:4] != b"RIFF" or raw[8:12] != b"WEBP":
                    raise Unavailable()
                return raw
            return json.loads(raw)
        except (FileExistsError, FileNotFoundError):
            raise
        except (HTTPException, OSError, ValueError):
            raise Unavailable() from None
        finally:
            conn.close()

    def entries(self, prefix, token=None):
        offset = 0
        while True:
            page = self.request("POST", "object/list/" + BUCKET, token, {
                "prefix": prefix, "limit": 100, "offset": offset,
                "sortBy": {"column": "name", "order": "asc"}})
            if not isinstance(page, list) or len(page) > 100:
                raise Unavailable()
            for item in page:
                if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                    raise Unavailable()
                name = item["name"]
                if prefix and not NAME.fullmatch(name):
                    raise Unavailable()
                yield name
            if len(page) < 100:
                return
            offset += len(page)

    def names(self, uid, token):
        prefix = str(UUID(str(uid))) + "/"
        return list(self.entries(prefix, token))

    def object(self, uid, name, token=None, data=None):
        if not NAME.fullmatch(name):
            raise ValueError("Nombre de objeto inválido")
        path = BUCKET + "/" + str(UUID(str(uid))) + "/" + name
        if data is None:
            return self.request("GET", "object/authenticated/" + path, token)
        return self.request("POST", "object/" + path, token, data)
