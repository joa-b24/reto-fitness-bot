from pathlib import Path
from threading import Thread

from flask import Flask, request

from backend.repositories.google_sheets import Worksheet, get_sheet
from .common import ResponseCache
from . import dashboard, planning, challenges, records


def create_app(sheet_provider=get_sheet, worker=Thread, build_dir=None):
    root = Path(__file__).resolve().parents[2]
    app = Flask(__name__, root_path=str(root))
    app.config["REACT_BUILD"] = build_dir or root / "static" / "dist"
    app.extensions.update(
        get_sheet=sheet_provider,
        worker=worker,
        response_cache=ResponseCache(lambda: Worksheet.revision),
    )
    for module in (dashboard, planning, challenges, records):
        app.register_blueprint(module.bp)

    @app.after_request
    def invalidate(response):
        # Incluso una escritura parcial puede haber cambiado una hoja.
        if request.method == "POST":
            app.extensions["response_cache"].clear()
        return response

    return app
