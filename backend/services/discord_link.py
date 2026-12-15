"""Puente de ensayo sin transporte. Los identificadores proceden del canal autenticado."""
from contextlib import contextmanager
from datetime import date
from hashlib import sha256
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from backend.repositories.dev_postgres import Records
from .diary_details import journal


class Pairing:
    """Código privado generado por el bot y canjeado por la sesión web en un solo proceso."""
    def __init__(self, clock=monotonic):
        self.clock = clock
        self.pending = {}
        self.lock = Lock()

    def issue(self, author_id):
        if type(author_id) is not int or author_id <= 0:
            raise ValueError("Identidad inválida")
        code = token_urlsafe(24)
        with self.lock:
            now = self.clock()
            self.pending = {k: v for k, v in self.pending.items()
                            if v[0] != author_id and v[1] > now}
            self.pending[sha256(code.encode()).digest()] = (author_id, now+300)
        return code

    def redeem(self, registry, session_uid, code):
        with self.lock:
            item = self.pending.pop(sha256(code.encode()).digest(), None)
        if not item or item[1] <= self.clock():
            raise PermissionError("Código no disponible")
        with registry.transaction():
            linked = registry.execute("""
                INSERT INTO fitquest.discord_connections(profile_id,discord_id)
                SELECT id,%s FROM fitquest.profiles WHERE active AND id=%s
                ON CONFLICT DO NOTHING RETURNING profile_id
            """, (str(item[0]), session_uid)).fetchone()
            if not linked:
                raise PermissionError("Vinculación no disponible")


@contextmanager
def _linked(registry, db, author_id):
    """La conexión de Registro usa el mismo rol limitado y versión del diario que Flask."""
    if type(author_id) is not int or author_id <= 0:
        raise PermissionError()
    with registry.transaction():
        row = registry.execute("SELECT profile_id FROM fitquest.discord_connections "
                               "WHERE discord_id=%s FOR SHARE", (str(author_id),)).fetchone()
        if not row:
            raise PermissionError()
        with db.transaction():
            records = Records(db, row[0], str(row[0]))
            active = records.activate()
            if not active:
                raise PermissionError()
            yield records, active[0]


def _day(day):
    return day.isoformat() if type(day) is date else day


def read_record(registry, db, author_id, day):
    """Uso privado del adaptador. Nunca enviar historial personal a un canal."""
    with _linked(registry, db, author_id) as (records, today):
        snapshot = journal(records, today, _day(day))
        return {key: snapshot[key] for key in ("day", "version", "values")}


def record(registry, db, author_id, day, changes, version):
    with _linked(registry, db, author_id) as (records, today):
        result = journal(records, today, _day(day), {"changes":changes, "version":version})
        return result["version"]
