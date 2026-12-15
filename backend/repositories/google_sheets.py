"""Adaptador de Google Sheets. Ninguna conexión al importar."""
import json
import os
from functools import lru_cache

from config import load_environment


@lru_cache(maxsize=1)
def connection():
    import gspread
    from google.oauth2.service_account import Credentials

    load_environment()
    scopes = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    raw = os.getenv("GOOGLE_CREDENTIALS")
    path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if raw:
        credentials = Credentials.from_service_account_info(json.loads(raw), scopes=scopes)
    elif path:
        credentials = Credentials.from_service_account_file(path, scopes=scopes)
    else:
        raise RuntimeError("Faltan GOOGLE_CREDENTIALS o GOOGLE_APPLICATION_CREDENTIALS")
    return gspread.authorize(credentials), os.getenv("SHEET_NAME", "Reto Fitness")


class Worksheet:
    """Las cuatro operaciones usadas por FitQuest. La revisión es local al proceso."""

    revision = object()

    def __init__(self, source):
        self.source = source

    def get_all_records(self, *args, **kwargs):
        return self.source.get_all_records(*args, **kwargs)

    def get_all_values(self, *args, **kwargs):
        return self.source.get_all_values(*args, **kwargs)

    def append_row(self, *args, **kwargs):
        result = self.source.append_row(*args, **kwargs)
        Worksheet.revision = object()
        return result

    def update_cell(self, *args, **kwargs):
        result = self.source.update_cell(*args, **kwargs)
        Worksheet.revision = object()
        return result


def get_sheet(name):
    client, title = connection()
    return Worksheet(client.open(title).worksheet(name))
