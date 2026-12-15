"""Conciliación de un conjunto fijo de ensayo. Sin archivos, red ni acceso a Sheets."""
from hashlib import sha256
import json

from backend.services.competition import award


def reconcile(db, uid, day):
    """Solo para tests en el clúster local descartable."""
    if not db.execute("SELECT current_database()='postgres' AND current_user='fixture' "
                      "AND inet_server_addr()='127.0.0.1'::inet").fetchone()[0]:
        raise ValueError("Solo instancia aislada")
    fixture = {"habit": ("lectura", 4), "points": 2, "photo": "fixture/example",
               "achievement": "fixture-import", "aggregate": "incompleto"}
    report = {"inserted": 0, "unchanged": 0, "unresolved": ["aggregate"]}
    with db.transaction():
        db.execute("INSERT INTO fitquest.daily_logs(profile_id,day) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                   (uid, day))
        for kind, value in fixture.items():
            key = f"{uid}/{day}/{kind}"
            digest = sha256(json.dumps(value).encode()).hexdigest()
            inserted = db.execute("""
                INSERT INTO fitquest.migration_records VALUES ('fixture',%s,%s,%s,%s,now())
                ON CONFLICT DO NOTHING
            """, (key, kind, key, digest)).rowcount
            if not inserted:
                existing = db.execute("SELECT fingerprint FROM fitquest.migration_records WHERE "
                    "source='fixture' AND source_key=%s AND destination=%s", (key, kind)).fetchone()
                if existing != (digest,):
                    raise ValueError("Diferencia de origen")
                report["unchanged"] += 1
                continue
            if kind == "habit":
                db.execute("INSERT INTO fitquest.habit_entries(profile_id,day,habit,value) "
                           "VALUES (%s,%s,%s,to_jsonb(%s::int))", (uid, day, *value))
            elif kind == "points":
                award(db, uid, day, "fixture", key, value)
            elif kind == "photo":
                db.execute("INSERT INTO fitquest.progress_photos(profile_id,day,object_ref,kind) "
                           "VALUES (%s,%s,%s,'fixture')", (uid, day, value))
            elif kind == "achievement":
                db.execute("INSERT INTO fitquest.achievements(code,title,rules) VALUES "
                           "(%s,'Demo','{}') ON CONFLICT DO NOTHING", (value,))
                db.execute("INSERT INTO fitquest.user_achievements VALUES (%s,%s,%s)", (uid, value, day))
            report["inserted"] += 1
    return report
