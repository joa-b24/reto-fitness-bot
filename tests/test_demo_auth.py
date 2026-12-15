from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import UUID

from demo_auth import preview
from backend.dev_sessions import COOKIE, ORIGIN
from backend.supabase_dev import ACCOUNTS, CheckError


class FakeAuth:
    def __init__(self):
        self.invalid = False
        self.offline = False
        self.closed = []

    def __call__(self, path, token=None, body=None):
        if self.offline:
            raise CheckError("offline")
        if path == "token?grant_type=password":
            if body["password"] != "fixture":
                raise CheckError("invalid", 400)
            account = body["email"].split("@")[0]
            return {"user": self("user", account), "access_token": account, "refresh_token": account, "expires_in": 60}
        if path == "token?grant_type=refresh_token":
            account = body["refresh_token"].split(".")[0]
            return {"user": self("user", account), "access_token": account,
                    "refresh_token": body["refresh_token"]+".x", "expires_in": 60}
        if path == "user":
            if self.invalid:
                raise CheckError("invalid", 401)
            return {"id": str(UUID(int=1+ACCOUNTS.index(token))), "role": "authenticated",
                    "email": token+"@fitquest.example", "email_confirmed_at": "fixture"}
        if path == "logout?scope=local":
            self.closed.append(token)
            return {}
        raise AssertionError(path)


class AuthFlow(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.auth = FakeAuth()
        self.app = preview(Path(folder.name), self.auth)
        self.app.testing = True
        self.c = self.app.test_client()

    def get(self, path="/api/auth/session"):
        return self.c.get(path, base_url=ORIGIN)

    def post(self, path, **data):
        return self.c.post("/api/"+path, json=data, base_url=ORIGIN, headers={"Origin": ORIGIN})

    def login(self, name):
        result = self.post("auth/login", account=name, password="fixture")
        self.assertEqual(result.json, {"account": name})
        self.assertIn("HttpOnly", result.headers["Set-Cookie"])
        self.assertIn("SameSite=Strict", result.headers["Set-Cookie"])
        self.assertEqual(self.get().json, {"account": name})

    def test_all_accounts_and_isolated_cache(self):
        for name in ACCOUNTS:
            self.login(name)
            self.assertEqual(self.get("/api/latest").json, [])
            record = dict(fecha="2026-11-15", entries=[dict(habito="pasos", valor=10)])
            other = "demo2" if name == "demo1" else "demo1"
            self.assertEqual(self.post("registro", user=other, **record).status_code, 403)
            for route in ("latest", "points", "kpi", "metas", "historia", "fotos", "plan"):
                self.assertEqual(self.get(f"/api/{route}?user={other}").status_code, 403)
            self.assertEqual(self.get(f"/api/latest?user={name}&user={other}").status_code, 403)
            self.assertEqual(self.post("registro", user=name, **record).json["results"][0]["puntos"], 8)
            self.assertEqual(self.get("/api/latest").json[0]["Usuario"], name)
        self.login("admin")
        self.assertEqual(len(self.get("/api/latest").json), 1)
        other_client = self.app.test_client()
        other_client.post("/api/auth/login", base_url=ORIGIN, headers={"Origin": ORIGIN},
                          json=dict(account="demo3", password="fixture"))
        self.get("/api/latest")
        self.assertEqual(other_client.get("/api/latest", base_url=ORIGIN).json[0]["Usuario"], "demo3")

    def test_denied_routes_and_credentials(self):
        self.assertEqual(self.get("/api/latest").status_code, 401)
        self.assertEqual(self.post("registro", user="admin").status_code, 401)
        self.assertEqual(self.post("auth/login", account="demo1", password="bad").status_code, 401)
        self.assertEqual(self.post("auth/login", account="real", password="fixture").status_code, 400)
        self.assertEqual(self.c.post("/api/auth/login", base_url=ORIGIN).status_code, 403)
        self.assertEqual(self.c.get("/api/auth/session").status_code, 403)
        self.login("admin")
        for path in ("/api/clear-cache", "/api/retos-debug", "/static/dist/index.html", "/demo1"):
            self.assertIn(self.get(path).status_code, (403, 404))

    def test_invalid_expired_and_offline(self):
        self.login("demo1")
        self.auth.invalid = True
        self.assertEqual(self.get().status_code, 401)
        self.auth.invalid = False
        self.assertEqual(self.get("/api/latest").status_code, 401)
        self.login("demo1")
        with patch("backend.dev_sessions.monotonic", return_value=10**12):
            self.assertEqual(self.get().status_code, 401)
        self.login("demo2")
        self.auth.offline = True
        self.assertEqual(self.post("registro", user="demo2").status_code, 503)
        self.assertFalse(self.post("auth/logout").json["remote"])
        self.assertEqual(self.get().status_code, 401)

    def test_scoped_requests_and_fixed_deadline(self):
        with patch("backend.dev_sessions.monotonic", return_value=100):
            self.login("demo2")
        with patch("backend.dev_sessions.monotonic", return_value=145):
            self.assertEqual(self.get().headers["X-FitQuest-Expires-In"], "15")
            self.assertEqual(self.get("/api/users").status_code, 404)
            self.assertEqual(self.c.get("/api/latest", base_url=ORIGIN,
                             headers={"X-FitQuest-Account": "demo1"}).status_code, 403)
        with patch("backend.dev_sessions.monotonic", return_value=161):
            self.assertEqual(self.get().status_code, 401)

    def test_logout_invalidates_copy(self):
        self.login("demo2")
        copied = self.c.get_cookie(COOKIE, domain="127.0.0.1", path="/api").value
        self.assertTrue(self.post("auth/logout").json["remote"])
        self.assertEqual(self.auth.closed, ["demo2"])
        self.c.set_cookie(COOKIE, copied, domain="127.0.0.1", path="/api")
        self.assertEqual(self.get().status_code, 401)
