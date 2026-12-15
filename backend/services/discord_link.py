"""Puente de ensayo sin transporte. Los identificadores proceden del canal autenticado."""
from contextlib import contextmanager
from datetime import date
from hashlib import sha256
from secrets import token_urlsafe

from backend.repositories.dev_postgres import Records
from .diary_details import journal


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


def issue_code(db, author_id):
    """El bot entrega el original por mensaje privado. La base solo recibe su huella."""
    if type(author_id) is not int or author_id <= 0:
        raise PermissionError()
    code = token_urlsafe(24)
    with db.transaction():
        db.execute("DELETE FROM fitquest.discord_codes WHERE expires_at<=now()")
        db.execute("""INSERT INTO fitquest.discord_codes VALUES (%s,%s,now()+interval '5 minutes')
            ON CONFLICT(discord_id) DO UPDATE SET digest=excluded.digest,expires_at=excluded.expires_at""",
            (str(author_id),sha256(code.encode()).hexdigest()))
    return code


def settings(db, data):
    from backend.repositories.dev_postgres import InvalidRecord
    op = data.get("action")
    if op not in ("link","enable","disable","unlink","status"):
        raise InvalidRecord()
    if not db.execute("SELECT to_regprocedure('fitquest.discord_settings(text,text)')").fetchone()[0]:
        if op=="status":
            return {"available":False}
        raise InvalidRecord()
    code = data.get("code","")
    if not isinstance(code,str) or len(code)>100:
        raise InvalidRecord()
    result = db.execute("SELECT fitquest.discord_settings(%s,%s)",
                        (op,sha256(code.strip().encode()).hexdigest())).fetchone()[0]
    if not result:
        raise InvalidRecord()
    return {"available":True,**result}
