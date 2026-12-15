"""Vista local efímera del frontend existente. Usar solo datos ficticios."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import abort, request
from isolated import ROOT, sandbox, target


def build(folder, accounts=None, persistent=False, extended=False, remote=False):
    frontend = ROOT / "frontend"
    users = [dict(id=k, label=k.upper(), initials=k[-1], slug=k) for k in (accounts or ("demo1", "demo2"))]
    profile = {"meals": [{"key": "cena", "label": "Cena", "time": "20:00"}],
               "pasosTarget": 10, "macroTargets": {"agua": 2, "calorias": 10, "proteina": 5}}
    if extended:
        profile["meals"] = [dict(key=k, label=label, time=hour) for k,label,hour in (
            ("desayuno","Desayuno","08:00"), ("snack1","Colación","11:00"),
            ("almuerzo","Comida","14:00"), ("snack2","Merienda","17:00"), ("cena","Cena","20:00"))]
    src = folder / "src"
    shutil.copytree(frontend / "src", src, ignore=shutil.ignore_patterns(
        "userProfiles.json", "constants.js", "cloudinary.js"))
    profiles = {u["id"]: profile for u in users}
    if extended:
        profiles["demo1"] = profiles["demo2"] = {**profile, "hard75": {"activo": True, "inicio": "2026-12-01",
            "aguaMin": 3.8, "lecturaMin": 20, "graciaHora": 12},
            "macroTargets": {"agua": 3.8, "calorias": 2100, "proteina": 90}}
    (src / "config/userProfiles.json").write_text(json.dumps(profiles))
    constants = (frontend / "src/lib/constants.js").read_text(encoding="utf8")
    _, marker, tail = constants.partition("export const DEFAULT_LANE_GOALS")
    if not marker:
        raise RuntimeError("Revisar formato de constants.js")
    (src / "lib/constants.js").write_text(
        "export const USERS = " + json.dumps(users) + "\n" + marker + tail, encoding="utf8")
    (src / "lib/cloudinary.js").write_text(
        "export const cloudinaryReady = false; export function uploadToCloudinary(){throw Error('Demo')}")
    html = (frontend / "index.html").read_text(encoding="utf8")
    if accounts:
        html = html.replace("/src/main.jsx", "/src/devAuth.jsx").replace('lang="en"', 'lang="es"').replace("<title>frontend", "<title>FitQuest · Desarrollo")
    if extended:
        mode = "supabase" if remote else "local"
        html = html.replace('<html lang="es"', f'<html data-lab="{mode}" lang="es"')
    if persistent:
        before = "new Date().toISOString().split('T')[0]"
        after = "new Intl.DateTimeFormat('sv-SE', {timeZone:'America/Mexico_City'}).format(new Date())"
        path = src / "lib/constants.js"
        updated = path.read_text(encoding="utf8").replace(before, after)
        if extended:
            updated = updated.replace("const d = new Date(date)", "const d = new Date(new Intl.DateTimeFormat('sv-SE', {timeZone:'America/Mexico_City'}).format(date) + 'T12:00:00')")
        path.write_text(updated, encoding="utf8")
    (folder / "index.html").write_text(html.replace("<body>", '<body><div style="background:#ffd858;color:black;text-align:center">DEMO LOCAL | Datos ficticios en memoria</div>'), encoding="utf8")
    if persistent:
        page = folder / "index.html"
        page.write_text(page.read_text(encoding="utf8").replace("Datos ficticios en memoria",
                        "fitquest-dev · Supabase · Solo datos ficticios" if remote else
                        "Laboratorio local · PostgreSQL · Solo datos ficticios" if extended else
                        "3D · Registro ficticio persistente en fitquest-dev"), encoding="utf8")
    subprocess.run(["node", str(frontend / "node_modules/vite/bin/vite.js"), "build"],
                   cwd=folder, check=True)


def preview(folder):
    fx = sandbox(frozen=False)
    fx.keep_alive.app.config["REACT_BUILD"] = folder / "dist"
    app = fx.keep_alive.app
    for user in ("demo1", "demo2"):
        fx.sheet("Metas").rows.append(target(user))
    fx.sheet("Leaderboard").values = [["Usuario", "Puntos"], ["demo1", "0"], ["demo2", "0"]]

    @app.before_request
    def restrict():
        if request.endpoint == "static" or request.method == "POST" and request.path != "/api/registro":
            abort(403)

    @app.after_request
    def local_only(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:")
        return response

    return app


if __name__ == "__main__":
    with TemporaryDirectory(dir=ROOT / "frontend") as temp:
        folder = Path(temp)
        build(folder)
        app = preview(folder)
        if "--check" in sys.argv:
            client = app.test_client()
            assert b"DEMO LOCAL" in client.get("/").data
            assert client.post("/api/vision").status_code == 403
            result = client.post("/api/registro", json={"user": "demo1", "fecha": "2026-11-15",
                                 "entries": [{"habito": "pasos", "valor": 10}]})
            assert result.json["results"][0]["puntos"] == 8
            assert client.get("/api/latest").json[0]["Usuario"] == "demo1"
            for route in ("kpi", "ranking", "points", "plan", "retos", "checkpoints",
                          "metas", "vision", "logros-usuario", "hard75", "heatmap"):
                response = client.get(f"/api/{route}?user=demo1")
                assert response.status_code == 200 and response.is_json, route
            print("Demo OK")
        else:
            app.run(host="127.0.0.1", port=8080, debug=False, use_reloader=False, threaded=False)
