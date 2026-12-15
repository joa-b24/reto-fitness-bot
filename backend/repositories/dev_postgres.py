"""3D · Persistencia del registro de ensayo. Todas las operaciones requieren una transacción."""
from datetime import date
import json
from pathlib import Path
from math import isfinite

from psycopg.types.json import Jsonb

HEALTH = {"peso": "kg", "cintura": "cm"}
LIMITS = json.loads((Path(__file__).resolve().parents[2] / "frontend/src/config/recordLimits.json")
                    .read_text(encoding="utf8"))


class InvalidRecord(ValueError):
    pass


class Records:
    def __init__(self, db, uid, account):
        self.db, self.uid, self.account = db, uid, account
        self.day = None
        self.season = None

    def activate(self):
        self.db.execute("SELECT set_config('fitquest.uid', %s, true)", (str(self.uid),))
        return self.db.execute("""
            SELECT (current_timestamp AT TIME ZONE timezone)::date
            FROM fitquest.profiles WHERE id=%s AND active
        """, (self.uid,)).fetchone()

    def prepare(self, body, today):
        try:
            self.day = date.fromisoformat(body["fecha"])
        except (KeyError, TypeError, ValueError):
            raise InvalidRecord() from None
        if self.day > today or self.day.isoformat() != body["fecha"]:
            raise InvalidRecord()
        entries = body.get("entries")
        if not isinstance(entries, list) or not entries or len(entries) > 32:
            raise InvalidRecord()
        valid = set(HEALTH).union(row[0] for row in self.db.execute("SELECT code FROM fitquest.habits"))
        for item in entries:
            if not isinstance(item, dict) or not isinstance(item.get("habito"), str):
                raise InvalidRecord()
            key = item["habito"].strip().lower()
            if key not in valid:
                raise InvalidRecord()
            valid.remove(key)
            value = item.get("valor")
            if key == "tipo_ejercicio":
                if not isinstance(value, str) or not value.strip() or len(value) > 256 or "\x00" in value:
                    raise InvalidRecord()
            else:
                try:
                    rule = LIMITS.get(key, {})
                    if (type(value) not in (float, int) or not isfinite(value)
                            or not 0 <= value <= rule.get("max", 10000000)
                            or (rule.get("integer") and value != int(value))):
                        raise InvalidRecord()
                except (TypeError, ValueError, OverflowError):
                    raise InvalidRecord() from None
        result = self.db.execute("""
            SELECT id FROM fitquest.seasons WHERE %s BETWEEN starts_on AND ends_on
        """, (self.day,)).fetchall()
        if len(result) != 1:
            raise InvalidRecord()
        self.season = result[0][0]
        self.db.execute("""
            INSERT INTO fitquest.daily_logs(profile_id,day) VALUES (%s,%s)
            ON CONFLICT (profile_id,day) DO UPDATE SET updated_at=now()
        """, (self.uid, self.day))

    def targets(self, today):
        return [{"Usuario": self.account, "Hábito": label, "Tipo": direction,
                 "Meta": float(target), "Puntos": float(points), "Antimeta": anti, "Unidad": "",
                 "PenaltyUnit": unit, "PenaltyPerUnit": rate}
                for label, direction, target, points, anti, unit, rate in self.db.execute("""
                    SELECT h.label,t.direction,t.target,t.points,t.anti_target,t.penalty_unit,t.penalty_rate
                    FROM fitquest.habit_targets t JOIN fitquest.habits h ON h.code=t.habit
                    WHERE t.profile_id=%s AND t.validity @> %s::date
                """, (self.uid, self.day or today))]

    def get_all_records(self):
        rows = self.db.execute("""
            SELECT h.day,h.habit,h.value,h.met,e.points
            FROM fitquest.habit_entries h LEFT JOIN fitquest.point_events e
              ON e.profile_id=h.profile_id AND e.origin_type='habit' AND e.origin_key=h.id::text
              AND e.rule_key='demo'
            WHERE h.profile_id=%s
            UNION ALL
            SELECT day,metric,to_jsonb(value),NULL,NULL FROM fitquest.health_measurements
            WHERE profile_id=%s
            UNION ALL SELECT e.day,CASE WHEN origin_type='habit' THEN split_part(origin_key,':',2)
                                       ELSE origin_type END,
                CASE WHEN e.origin_type<>'habit' THEN to_jsonb(1)
                     WHEN jsonb_typeof(v)='array' THEN to_jsonb(jsonb_array_length(v)) ELSE v END,
                CASE WHEN e.origin_type='habit' THEN e.points>0 END,e.points
            FROM fitquest.point_events e JOIN fitquest.daily_logs d ON e.profile_id=d.profile_id AND e.day=d.day
            CROSS JOIN LATERAL (SELECT to_jsonb(d)->'details'->'custom'->split_part(e.origin_key,':',2) AS v) x
            WHERE e.profile_id=%s AND (origin_type<>'habit' OR origin_key LIKE '%%:custom-%%') ORDER BY 1,2
        """, (self.uid, self.uid, self.uid))
        return [{"Usuario": self.account, "Fecha": day.isoformat(), "Hábito": code.capitalize(),
                 "Valor": value, "Cumplido": "" if met is None else int(met),
                 "Puntos": "" if points is None else float(points)}
                for day, code, value, met, points in rows]

    def append_row(self, values):
        account, day, habit, value, met, points = values
        if account != self.account or not self.day or day != self.day.isoformat():
            raise InvalidRecord()
        code = habit.lower()
        args = (self.uid, self.day, code)
        health = code in HEALTH
        previous = self.db.execute(
            "SELECT value FROM fitquest.health_measurements WHERE profile_id=%s AND day=%s AND metric=%s"
            if health else
            "SELECT value FROM fitquest.habit_entries WHERE profile_id=%s AND day=%s AND habit=%s",
            args).fetchone()
        if previous and previous[0] != value:
            self.db.execute("""
                INSERT INTO fitquest.entry_revisions(profile_id,entity,record_key,previous_value)
                VALUES (%s,%s,%s,%s)
            """, (self.uid, "health" if health else "habit", day+":"+code,
                  Jsonb(float(previous[0]) if health else previous[0])))
        if health:
            self.db.execute("""
                INSERT INTO fitquest.health_measurements(profile_id,day,metric,value,unit)
                VALUES (%s,%s,%s,%s,%s) ON CONFLICT (profile_id,day,metric)
                DO UPDATE SET value=excluded.value
            """, (*args, value, HEALTH[code]))
            return
        entry = self.db.execute("""
            INSERT INTO fitquest.habit_entries(profile_id,day,habit,value,met)
            VALUES (%s,%s,%s,%s,%s) ON CONFLICT (profile_id,day,habit)
            DO UPDATE SET value=excluded.value,met=excluded.met RETURNING id
        """, (*args, Jsonb(value), None if met == "" else bool(met))).fetchone()[0]
        if met != "":
            self.db.execute("""
                INSERT INTO fitquest.point_events(season_id,profile_id,day,origin_type,origin_key,rule_key,points)
                VALUES (%s,%s,%s,'habit',%s,'demo',%s)
                ON CONFLICT (profile_id,origin_type,origin_key,rule_key)
                DO UPDATE SET points=excluded.points
            """, (self.season, self.uid, self.day, str(entry), points))
