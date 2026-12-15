"""Lectura y corrección parcial de un día bajo la identidad de la transacción."""
from datetime import date

from psycopg.types.json import Jsonb

from backend.repositories.dev_postgres import HEALTH, InvalidRecord
from . import daily_goals
from .scoring import record_habit, record_measurement

MEALS = ("desayuno", "snack1", "almuerzo", "snack2", "cena")
TRAINING = {"sesiones","sesion_exterior","ejercicio","tipo_ejercicio","rpe"}


def parse_day(raw):
    try:
        day = date.fromisoformat(raw)
        if day.isoformat() != raw:
            raise InvalidRecord()
        return day
    except (ValueError, TypeError):
        raise InvalidRecord() from None


def read_day(records, day):
    db, uid = records.db, records.uid
    stamp = db.execute("SELECT updated_at FROM fitquest.daily_logs WHERE profile_id=%s AND day=%s",
                       (uid, day)).fetchone()
    values = dict(db.execute("""
        SELECT habit,value FROM fitquest.habit_entries WHERE profile_id=%s AND day=%s
        UNION ALL SELECT metric,to_jsonb(value) FROM fitquest.health_measurements
        WHERE profile_id=%s AND day=%s
    """, (uid, day, uid, day)).fetchall())
    return dict(day=day.isoformat(), version=stamp[0].isoformat() if stamp else None, values=values)


def remove(records, day, code, previous):
    db, uid = records.db, records.uid
    db.execute("""
        INSERT INTO fitquest.entry_revisions(profile_id,entity,record_key,previous_value)
        VALUES (%s,%s,%s,%s)
    """, (uid, "health" if code in HEALTH else "habit", f"{day}:{code}", Jsonb(previous)))
    if code in HEALTH:
        db.execute("DELETE FROM fitquest.health_measurements WHERE profile_id=%s AND day=%s AND metric=%s",
                   (uid, day, code))
    else:
        row = db.execute("DELETE FROM fitquest.habit_entries WHERE profile_id=%s AND day=%s AND habit=%s "
                         "RETURNING id", (uid, day, code)).fetchone()
        db.execute("DELETE FROM fitquest.point_events WHERE profile_id=%s AND origin_type='habit' "
                   "AND origin_key=%s AND rule_key='demo'", (uid, str(row[0])))


class Conflict(Exception):
    pass


def patch_day(records, day, today, changes, version, *, derived=None):
    if day > today or not isinstance(changes, dict) or not changes:
        raise InvalidRecord()
    db, uid = records.db, records.uid
    db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{uid}/{day}",))
    current = read_day(records, day)
    if not derived and version != current["version"]:
        raise Conflict()
    valid = set(HEALTH).union(row[0] for row in db.execute("SELECT code FROM fitquest.habits"))
    if not changes.keys() <= valid or (not derived and (TRAINING | {"comidas"}) & changes.keys()):
        raise InvalidRecord()
    values = current["values"]
    changes = changes.copy()
    for key, val in changes.items():
        if val is None:
            continue
        if type(val) is bool:
            raise InvalidRecord()
        if (key == "pasos" and (type(val) is not int or val < 50)) or (
                key in HEALTH and (type(val) not in (float,int) or val <= 0)):
            raise InvalidRecord()
        if key == "tipo_ejercicio" and derived == "training":
            continue
        if type(val) not in (int, float) or val < 0 or val > 10000000:
            raise InvalidRecord()
        if key in (*MEALS, "foto", "sin_azucar") and val not in (0, 1):
            raise InvalidRecord()
    if changes.keys() & set(MEALS):
        merged = values | changes
        changes["comidas"] = (sum(merged.get(k) == 1 for k in MEALS)
                              if any(merged.get(k) is not None for k in MEALS) else None)
    changes = {k: v for k,v in changes.items() if values.get(k) != v}
    if not changes:
        return current
    entries = [dict(habito=k, valor=v) for k,v in changes.items() if v is not None]
    if entries:
        records.prepare({"fecha": day.isoformat(), "entries": entries}, today)
    else:
        db.execute("UPDATE fitquest.daily_logs SET updated_at=clock_timestamp() WHERE profile_id=%s AND day=%s",
                   (uid,day))
    rules = daily_goals.rules(records,day)
    for key, val in changes.items():
        if val is None:
            remove(records, day, key, values[key])
        elif key in rules:
            record_habit(records, records.account, day.isoformat(), key, val, rules[key])
        else:
            record_measurement(records, records.account, day.isoformat(), key, val)
    return read_day(records, day)
