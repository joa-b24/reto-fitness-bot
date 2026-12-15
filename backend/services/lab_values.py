"""Validación de entradas de los módulos del laboratorio."""
from math import isfinite
from uuid import UUID

from backend.repositories.dev_postgres import InvalidRecord


def identifier(raw):
    try:
        return UUID(str(raw))
    except ValueError:
        raise InvalidRecord() from None


def number(raw, minimum=0):
    if type(raw) not in (int,float) or not minimum <= raw <= 1e9 or not isfinite(raw):
        raise InvalidRecord()
    return raw


def label(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>200 or "\x00" in raw:
        raise InvalidRecord()
    return raw.strip()


def log_day(db, uid, day, today):
    if day > today:
        raise InvalidRecord()
    db.execute("INSERT INTO fitquest.daily_logs(profile_id,day) VALUES (%s,%s) ON CONFLICT DO NOTHING",
               (uid,day))
