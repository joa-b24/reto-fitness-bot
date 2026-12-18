"""Fotos privadas por cuenta y sesión."""
import re
from datetime import date
from io import BytesIO
from pathlib import Path
from uuid import UUID

from flask import abort, g, request, send_file
from PIL import Image, ImageOps

from backend.services.diary import parse_day


def install(app):
    def directory():
        root = app.config.get("DEMO_PHOTOS")
        if not root:
            abort(404)
        base = Path(root).resolve()
        folder = base / str(UUID(str(g.account_id)))
        if folder.is_symlink() or folder.resolve().parent != base:
            abort(404)
        return folder

    def photos():
        result = []
        for file in sorted(directory().glob("*.jpg"), reverse=True):
            try:
                label, _, asset = file.stem.partition("_")
                day = date.fromisoformat(label)
            except ValueError:
                continue
            if (file.is_symlink() or not file.is_file() or day.isoformat() != label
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
        path = directory() / (day + ("_"+asset if asset else "") + ".jpg")
        if path.is_symlink():
            abort(404)
        if request.method == "GET":
            if not path.is_file():
                abort(404)
            return send_file(path, mimetype="image/jpeg", conditional=False, etag=False)
        if request.content_length is None or request.content_length > 6 * 1024**2:
            abort(413)
        if path.exists() or any(directory().glob(day+"_*.jpg")):
            abort(409)
        try:
            with Image.open(BytesIO(request.get_data()), formats=["JPEG","PNG","WEBP"]) as img:
                if img.width * img.height > 16000000 or getattr(img, "is_animated", False):
                    abort(413)
                img.thumbnail((1280,1280))
                clean = ImageOps.exif_transpose(img).convert("RGB")
                clean.info.clear()
                buf = BytesIO()
                clean.save(buf, format="JPEG", quality=85)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            abort(400)
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            with path.open("xb") as out:
                out.write(buf.getvalue())
        except FileExistsError:
            abort(409)
        except OSError:
            abort(503)
        return {"ok": True}
