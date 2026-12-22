"""Sesiones de servidor para un proceso. Serializar peticiones de la misma sesión."""
from dataclasses import dataclass, field
import re
from secrets import token_urlsafe
from time import monotonic
from uuid import UUID

from flask import abort, g, jsonify, request
from werkzeug.datastructures import ImmutableMultiDict

from .supabase_dev import ACCOUNTS, CheckError

COOKIE = "fq_dev_session"
ORIGIN = "http://127.0.0.1:8081"
READS = frozenset("/api/" + route for route in (
    "latest ranking points habits heatmap kpi checkpoints vision plan metas "
    "fotos storage-status historia retos logros logros-usuario hard75").split())


@dataclass
class Session:
    name: str
    uid: UUID
    token: str = field(repr=False)
    refresh: str = field(repr=False)
    expires: float
    checked: float
    photo_scope: str = field(default_factory=lambda: token_urlsafe(12))
    linked: dict = field(default_factory=dict)
    viewing: str | None = None
    email: str | None = field(default=None, repr=False)
    token_expires: float | None = None


def validate(user, session):
    if not isinstance(user, dict):
        raise CheckError("Identidad inválida", 401)
    if (user.get("id") != str(session.uid) or user.get("role") != "authenticated"
            or user.get("email") != (session.email or session.name + "@fitquest.example")
            or user.get("is_anonymous") or not user.get("email_confirmed_at")):
        raise CheckError("Identidad inválida", 401)


def verify(call, session):
    # Las renovaciones se serializan por cookie. El límite de sesión sigue siendo fijo.
    now = monotonic()
    if session.token_expires and session.token_expires > now + 90:
        try:
            user = call("user", session.token)
        except CheckError as error:
            if error.status != 401:
                raise
        else:
            validate(user, session)
            session.checked = now
            return
    result = call("token?grant_type=refresh_token", body={"refresh_token": session.refresh})
    validate(result.get("user"), session)
    token, refresh, ttl = (result.get(k) for k in ("access_token", "refresh_token", "expires_in"))
    if not (isinstance(token, str) and token and isinstance(refresh, str) and refresh
            and type(ttl) is int and ttl > 0):
        raise CheckError("Sesión inválida", 401)
    session.token, session.refresh = token, refresh
    if session.token_expires is not None:
        session.token_expires = now + ttl
    else:
        session.expires = min(session.expires, now + ttl)
    if monotonic() >= session.expires:
        raise CheckError("Sesión caducada", 401)
    session.checked = now


def install(app, call, profile_check=None, admin_check=None):
    sessions = {}
    directory = app.config.get("FQ_DIRECTORY")
    accounts = tuple(directory) if directory else ACCOUNTS
    cookie = app.config.get('DEV_COOKIE', COOKIE)
    app.config["MAX_CONTENT_LENGTH"] = 65536

    def revoke(token):
        try:
            call("logout?scope=local", token)
            return True
        except CheckError:
            return False

    def close(root):
        results = [revoke(item.token) for item in (root, *root.linked.values())]
        return all(results)

    def can_switch(root):
        return bool(app.config.get("DEV_FEATURES") and (directory or root.name == "admin")
                    and admin_check and admin_check(root.uid))

    def identity_data(root):
        data = {"account": root.viewing or root.name}
        if g.get("can_switch"):
            data["canSwitch"] = True
        if directory:
            data["users"] = [dict(id=name, label=name, initials=name[:2].upper(), slug=name)
                             for name in accounts if name == root.name or g.get("can_switch")]
        response = jsonify(data)
        active = root.linked[root.viewing] if root.viewing else root
        remaining = min(root.expires, active.expires) - monotonic()
        response.headers["X-FitQuest-Expires-In"] = str(max(0, int(remaining)))
        return response

    @app.errorhandler(CheckError)
    def auth_error(error):
        status = 401 if error.status in (400, 401, 403, 422) else 429 if error.status == 429 else 503
        return jsonify(error="auth"), status

    @app.before_request
    def protect():
        if request.host_url.rstrip("/") != app.config.get("DEV_ORIGIN", ORIGIN):
            abort(403)
        if request.endpoint == "static":
            abort(404)
        if request.method != "GET" and request.headers.get("Origin") != app.config.get("DEV_ORIGIN", ORIGIN):
            abort(403)
        if request.endpoint == "dashboard.serve_react":
            if request.path == "/" or request.path.startswith("/assets/"):
                return
            abort(404)
        if request.endpoint in ("login", "healthz", "set_password"):
            return
        sid = request.cookies.get(cookie)
        session = sessions.get(sid)
        if request.endpoint == "logout":
            return
        if not session or session.expires <= monotonic():
            sessions.pop(sid, None)
            abort(401)
        if request.endpoint == "identity" or request.method == "POST" or monotonic() - session.checked >= 30:
            try:
                verify(call, session)
            except CheckError as error:
                if error.status in (400, 401, 403, 422):
                    sessions.pop(sid, None)
                raise
        g.root = session
        if directory and request.endpoint == "identity" and not profile_check(session.uid, session.name):
            sessions.pop(sid, None)
            abort(403)
        if session.viewing or request.endpoint in ("switch_account", "identity"):
            g.can_switch = can_switch(session)
        if request.endpoint == "switch_account":
            if not g.can_switch:
                abort(403)
            return
        if session.viewing:
            if request.endpoint == "discord_settings":
                abort(403)
            if not g.can_switch:
                sessions.pop(sid, None)
                abort(403)
            active = session.linked[session.viewing]
            try:
                if active.expires <= monotonic():
                    raise CheckError("Cuenta caducada", 401)
                if request.endpoint == "identity" or request.method == "POST" or monotonic() - active.checked >= 30:
                    verify(call, active)
            except CheckError as error:
                if error.status in (400, 401, 403, 422):
                    del session.linked[session.viewing]
                    session.viewing = None
                raise
            session = active
        g.account = session.name
        g.account_id = session.uid
        if request.endpoint == "identity":
            return
        if request.headers.get("X-FitQuest-Account", g.account) != g.account:
            abort(403)
        if request.path == "/api/users":
            abort(404)
        if request.args.getlist("user") not in ([], [g.account]):
            abort(403)
        g.photo_scope = session.photo_scope
        g.photo_token = session.token
        if app.config.get("DEV_FEATURES") and request.endpoint == "progress_photo":
            request.max_content_length = 6 * 1024**2
            if request.method == "GET" and request.args.getlist("view") != [g.photo_scope]:
                abort(403)
            if request.method == "POST" and request.headers.get("X-FitQuest-Account") != g.account:
                abort(403)
            return
        if request.method == "GET" and "user" not in request.args:
            # Las vistas heredadas aún esperan el filtro. La identidad la fija la sesión.
            params = request.args.copy()
            params["user"] = g.account
            request.args = ImmutableMultiDict(params)
        if app.config.get("DEV_FEATURES") and request.endpoint in (
                "manage", "competition", "complete_challenge", "edit", "modules", "discord_settings", "planning.api_vision_post"):
            if request.method == "GET" and request.args.getlist("user") == [g.account]:
                return
            body = request.get_json(silent=True)
            if request.method == "POST" and isinstance(body, dict) and body.get("user") == g.account:
                return
            abort(403)
        if request.method == "GET" and request.path in READS:
            return
        if request.method == "POST" and request.path == "/api/registro":
            if app.config.get("DEV_FEATURES"):
                abort(403)
            data = request.get_json(silent=True)
            if isinstance(data, dict) and data.get("user") == g.account:
                return
        abort(403)

    def authenticate(name, password, now):
        email = directory[name]["email"] if directory else name + "@fitquest.example"
        result = call("token?grant_type=password", body={
            "email": email, "password": password})
        token = result.get("access_token")
        if not isinstance(token, str) or not token:
            abort(401)
        try:
            uid = UUID(result["user"]["id"])
            ttl = min(3600, int(result["expires_in"]))
            refresh = result["refresh_token"]
            if not isinstance(refresh, str) or not refresh:
                abort(401)
            if ttl <= 0:
                abort(401)
            token_expires = now + ttl if directory else None
            if directory:
                ttl = 3600
            session = Session(name, uid, token, refresh, now + ttl, now, email=email, token_expires=token_expires)
            if directory and str(uid) != directory[name]["uid"]:
                abort(403)
            validate(result["user"], session)
            if profile_check and not profile_check(uid, name):
                abort(403)
            if monotonic() >= session.expires:
                abort(401)
        except (KeyError, ValueError, TypeError, AttributeError):
            revoke(token)
            abort(401)
        except Exception:
            revoke(token)
            raise
        return session, ttl

    if directory and profile_check:
        @app.post("/api/auth/password")
        def set_password():
            request.max_content_length = 4096
            data = request.get_json(silent=True)
            if not isinstance(data, dict):
                abort(400)
            kind, proof, password = (data.get(k) for k in ("type", "token_hash", "password"))
            if (kind not in ("invite", "recovery") or not isinstance(proof, str)
                    or not re.fullmatch(r"[a-zA-Z0-9_-]{32,256}", proof)):
                abort(400)
            if (not isinstance(password, str) or len(password) < 12 or not password.strip()
                    or re.search(r"[\x00\ud800-\udfff]", password) or len(password.encode()) > 72):
                return {"error": "password"}, 400
            # La verificación consume el enlace. No crear sesión de FitQuest.
            result = call("verify", body={"type": kind, "token_hash": proof})
            token = result.get("access_token")
            if not isinstance(token, str) or not token:
                abort(403)
            try:
                user = result.get("user")
                if not isinstance(user, dict):
                    abort(403)
                name = next((alias for alias, row in directory.items()
                             if row["uid"] == user.get("id")), None)
                if not name:
                    abort(403)
                uid = UUID(directory[name]["uid"])
                identity = Session(name, uid, token, "", 0, 0, email=directory[name]["email"])
                validate(user, identity)
                if not profile_check(uid, name):
                    abort(403)
                try:
                    call("user", token, body={"password": password})
                except CheckError as error:
                    if error.status in (400, 422):
                        revoke(token)
                        return {"error": "rejected"}, 422
                    raise
            except Exception:
                revoke(token)
                raise
            for sid, root in list(sessions.items()):
                if root.uid == uid or any(item.uid == uid for item in list(root.linked.values())):
                    sessions.pop(sid, None)
            try:
                call("logout?scope=global", token)
                return {"ok": True, "remote": True}
            except CheckError:
                return {"ok": True, "remote": False}

    @app.post("/api/auth/switch")
    def switch_account():
        root = g.root
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or data.get("account") not in accounts:
            abort(400)
        if data.get("from") != (root.viewing or root.name):
            abort(409)
        name = data["account"]
        if name == root.name:
            root.viewing = None
            return identity_data(root)
        active = root.linked.get(name)
        if active and active.expires > monotonic():
            try:
                verify(call, active)
            except CheckError as error:
                if error.status not in (400, 401, 403, 422):
                    raise
                root.linked.pop(name)
                abort(428)
            if not profile_check(active.uid, name):
                abort(403)
        else:
            password = data.get("password")
            if not isinstance(password, str) or not password:
                abort(428)
            active, _ = authenticate(name, password, monotonic())
            root.linked[name] = active
        root.viewing = name
        return identity_data(root)

    @app.post("/api/auth/login")
    def login():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            abort(400)
        name, password = data.get("account"), data.get("password")
        if name not in accounts or not isinstance(password, str) or not password:
            abort(400)
        now = monotonic()
        for key, old in list(sessions.items()):
            if old.expires <= now:
                sessions.pop(key, None)
        if len(sessions) >= 32:
            abort(429)
        session, ttl = authenticate(name, password, now)
        g.can_switch = can_switch(session)
        previous = sessions.pop(request.cookies.get(cookie), None)
        if previous:
            close(previous)
        sid = token_urlsafe(32)
        sessions[sid] = session
        response = identity_data(session)
        response.set_cookie(cookie, sid, secure=bool(directory), httponly=True, samesite="Strict", max_age=ttl, path="/api")
        return response

    @app.get("/api/auth/session")
    def identity():
        return identity_data(g.root)

    @app.post("/api/auth/logout")
    def logout():
        session = sessions.pop(request.cookies.get(cookie), None)
        response = jsonify(closed=True, remote=not session or close(session))
        response.delete_cookie(cookie, path="/api", secure=bool(directory))
        return response

    @app.after_request
    def private(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        return response
