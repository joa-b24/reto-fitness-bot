"""Entrada WSGI y arranque web compatible con el proceso combinado."""
import os
from threading import Thread

from backend.api import create_app
from config import load_environment

app = create_app()


def run_web(debug=False):
    load_environment()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)), debug=debug)


def keep_alive():
    thread = Thread(target=run_web)
    thread.start()
    return thread


if __name__ == "__main__":
    run_web(debug=True)
