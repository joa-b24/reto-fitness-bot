"""Fotos privadas por cuenta y sesión."""
import re
from datetime import date
from io import BytesIO
from pathlib import Path
from uuid import UUID

from flask import abort, g, request, send_file
from PIL import Image, ImageOps

from backend.services.diary import parse_day
from backend.services.photo_files import compress, Oversized, warning
from backend.photo_bucket import Unavailable


def install(app):
    bucket = app.config.get("PHOTO_BUCKET")

    @app.errorhandler(Unavailable)
    def storage_error(_):
        return {"error": "Almacenamiento no disponible"}, 503

    @app.get("/api/storage-status")
    def storage_status():
        if not bucket:
            return {"warning": False}
        used = request.environ["fq.records"].db.execute(
            "SELECT fitquest.storage_bytes()").fetchone()[0]
        return {"warning": used is not None and warning(used, bucket.capacity)}

    def directory():
        root = app.config.get("DEMO_PHOTOS")
        if not root:
            abort(404)
        base = Path(root).resolve()
        folder = base / str(UUID(str(g.account_id)))
        if folder.is_symlink() or folder.resolve().parent != base:
            abort(404)
        return folder

    def files():
        if bucket:
            try:
                return [Path(n) for n in bucket.names(g.account_id, g.photo_token)]
            except FileNotFoundError:
                raise Unavailable() from None
        return [f for f in directory().glob("*") if f.suffix in (".jpg", ".webp")
                and not f.is_symlink() and f.is_file()]

    def photos():
        result = []
        for file in sorted(files(), reverse=True):
            try:
                label, _, asset = file.stem.partition("_")
                day = date.fromisoformat(label)
            except ValueError:
                continue
            if (day.isoformat() != label
                    or (asset and not re.fullmatch("[a-f0-9]{64}",asset))
                    or day > request.environ["fq.today"]):
                continue
            result.append(dict(fecha=file.stem, semana=day.isocalendar().week,
                               url=f"/api/progress-photo/{day}?view={g.photo_scope}" +
                                   (f"&asset={asset}" if asset else "")))
        return result

    app.view_functions["planning.api_fotos_get"] = photos

    @app.route("/api/progress-photo/<day>", methods=["GET","POST"])
    def progress_photo(day):
        asset = request.args.get("asset")
        if asset is not None and (request.method != "GET" or not re.fullmatch("[a-f0-9]{64}",asset)):
            abort(404)
        if day == "vision":
            if not asset:
                abort(404)
        elif parse_day(day).isoformat()!=day or parse_day(day) > request.environ["fq.today"]:
            abort(400)
        stem = day + ("_"+asset if asset else "")
        name = stem + (".webp" if app.config.get("WEBP_PHOTOS") else ".jpg")
        if request.method == "GET":
            if bucket:
                try:
                    raw = bucket.object(g.account_id, name, g.photo_token)
                except FileNotFoundError:
                    abort(404)
                return send_file(BytesIO(raw), mimetype="image/webp", conditional=False, etag=False)
            for suffix, mime in ((".webp", "image/webp"), (".jpg", "image/jpeg")):
                path = directory() / (stem + suffix)
                if path.is_file() and not path.is_symlink():
                    return send_file(path, mimetype=mime, conditional=False, etag=False)
            abort(404)
        if request.content_length is None or request.content_length > 6 * 1024**2:
            abort(413)
        if any(f.stem == day or f.stem.startswith(day+"_") for f in files()):
            abort(409)
        try:
            if app.config.get("WEBP_PHOTOS"):
                data = compress(request.get_data())
            else:
                with Image.open(BytesIO(request.get_data()), formats=["JPEG","PNG","WEBP"]) as img:
                    if img.width * img.height > 16000000 or getattr(img, "is_animated", False):
                        abort(413)
                    img.thumbnail((1280,1280))
                    clean = ImageOps.exif_transpose(img).convert("RGB")
                    clean.info.clear()
                    buf = BytesIO()
                    clean.save(buf, format="JPEG", quality=85)
                    data = buf.getvalue()
        except Oversized:
            abort(413)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            abort(400)
        try:
            if bucket:
                bucket.object(g.account_id, name, g.photo_token, data)
            else:
                path = directory() / name
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with path.open("xb") as out:
                    out.write(data)
        except FileExistsError:
            abort(409)
        except OSError:
            abort(503)
        return {"ok": True}
