"""T-06. Ensayo privado en clúster descartable. El informe solo contiene conteos."""
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
import re
from urllib.parse import urlsplit

from scripts.sheets_sample import EXTRA


def digest(value):
    return sha256(json.dumps(value, default=str, ensure_ascii=False).encode()).hexdigest()


def number(value):
    parsed = Decimal(str(value))
    if not parsed.is_finite():
        raise ValueError()
    return parsed


def parse_date(value):
    if type(value) is int:
        value = (date(1899, 12, 30) + timedelta(days=value)).isoformat()
    day = date.fromisoformat(value)
    if day.year < 2000 or day > datetime.now(ZoneInfo("America/Mexico_City")).date():
        raise ValueError()
    return day


@dataclass(frozen=True)
class Fact:
    owner: object
    day: date
    kind: str
    code: str
    value: object
    met: bool | None = None
    points: Decimal | None = None
    previous: tuple = ()

    @property
    def key(self):
        return digest((self.owner, self.day, self.kind, self.code))

    @property
    def fingerprint(self):
        return digest((self.key, self.value, self.met, self.points, self.previous))

    def revisions(self):
        for n, (value, met, points) in enumerate(self.previous, 1):
            raw = json.dumps(dict(value=value, met=met, points=points, order=n), default=str, sort_keys=True)
            yield self.owner, self.kind, self.key, raw


def prepare(tables, accounts, *, latest=False):
    """El mapa explícito es exclusivo del ensayo. No inferir cuentas por orden de filas."""
    if len(set(accounts.values())) != len(accounts):
        raise ValueError("Mapa ambiguo")
    issues = Counter()
    candidates = defaultdict(list)
    catalog = Counter(str(row[0]).strip() for row in tables["Logros"] if row)
    for tab in ("Datos", "LogrosUsuario", "Fotos"):
        for row in tables[tab]:
            try:
                who, *fields = row
                if who not in accounts:
                    issues["cuenta_sin_mapa"] += 1
                    continue
                uid = accounts[who]
                if tab == "LogrosUsuario":
                    code, when = fields
                    code = str(code).strip()
                    if not code or catalog[code] != 1:
                        issues["logro_sin_referencia_unica"] += 1
                        continue
                    fact = Fact(uid, parse_date(when), "achievement", digest(code), True)
                    group = (uid, fact.kind, fact.code)
                elif tab == "Fotos":
                    when, week, url, note, kind = fields
                    link = urlsplit(url)
                    if link.scheme != "https" or not link.hostname or link.username or link.password:
                        raise ValueError()
                    # Comprobar la relación sin copiar URL, nota ni contenido al ensayo.
                    fact = Fact(uid, parse_date(when), "photo", digest(url), digest([week, note, kind]))
                    group = (uid, fact.kind, fact.code)
                else:
                    when, name, value, met, score = fields
                    day, code = parse_date(when), name.strip().lower()
                    if met not in ("", 0, 1, "0", "1"):
                        raise ValueError()
                    passed = None if met == "" else bool(int(met))
                    points = None if score == "" else number(score)
                    if code in {"peso", "cintura"}:
                        if points is None and passed is None and number(value) == 0:
                            issues["medicion_apartada"] += 1
                            continue
                        if points is not None or passed is not None or number(value) <= 0:
                            raise ValueError()
                        fact = Fact(uid, day, "health", code, number(value))
                    elif code in EXTRA | {"lectura", "duolingo", "foto"}:
                        if (points is None) != (passed is None):
                            raise ValueError()
                        fact = Fact(uid, day, "habit", code, number(value), passed, points)
                    elif code == "tipo_ejercicio" and points is None and str(value).strip():
                        fact = Fact(uid, day, "activity", code, str(value), passed)
                    elif re.fullmatch(r"(?:mini|semanal|bingo) \(.+\)|logro: .+", code) and points is not None:
                        # El bono procede únicamente de Datos. LogrosUsuario no vuelve a otorgarlo.
                        fact = Fact(uid, day, "bonus", digest(code), number(value), passed, points)
                    else:
                        issues["sin_correspondencia"] += 1
                        continue
                    group = fact.key
                candidates[group].append(fact)
            except (ValueError, TypeError, InvalidOperation, OverflowError, AttributeError):
                issues["invalidas"] += 1
    clean = []
    for group in candidates.values():
        if len(group) == 1:
            clean.append(group[0])
            continue
        issues["filas_repetidas"] += len(group)
        if len(set(group)) == 1:
            issues["grupos_identicos"] += 1
        else:
            issues["grupos_divergentes"] += 1
            if len({fact.points for fact in group}) > 1:
                issues["divergentes_con_puntos_distintos"] += 1
        if latest and group[-1].kind in {"habit", "health", "activity"}:
            # Sin marca horaria en Datos, prevalece la última fila física del grupo.
            previous = tuple((r.value, r.met, r.points) for r in group[:-1])
            clean.append(replace(group[-1], previous=previous))
            issues["revisiones"] += len(previous)
        else:
            issues["pendientes"] += len(group)
    return clean, issues


def local_only(db):
    if db.execute("""SELECT current_user='fixture' AND current_database() IN ('postgres','restore_test')
                     AND inet_server_addr()='127.0.0.1'::inet AND to_regprocedure('auth.uid()') IS NOT NULL
                     AND current_setting('fitquest.rehearsal',true)='on'""").fetchone() != (True,):
        raise ValueError("Solo clúster temporal del ensayo")


def load(db, facts, *, release=False):
    local_only(db)
    created = 0
    with db.transaction():
        seasons = db.execute("SELECT id,starts_on,ends_on FROM fitquest.seasons").fetchall()
        existing = dict(db.execute("SELECT source_key,fingerprint FROM fitquest.migration_records "
                                   "WHERE source='history'").fetchall())
        if set(existing) - {f.key for f in facts}:
            raise ValueError("Origen incompleto o claves modificadas")
        for f in facts:
            if f.key in existing:
                if existing[f.key] != f.fingerprint:
                    raise ValueError("Cambio de origen")
                continue
            args = (f.owner, f.day)
            db.execute("INSERT INTO fitquest.daily_logs(profile_id,day) VALUES (%s,%s) ON CONFLICT DO NOTHING", args)
            target = f.code
            if f.kind in ("habit", "activity"):
                sql_type = "numeric" if f.kind == "habit" else "text"
                target = str(db.execute("INSERT INTO fitquest.habit_entries(profile_id,day,habit,value,met) "
                    f"VALUES (%s,%s,%s,to_jsonb(%s::{sql_type}),%s) RETURNING id",
                    (*args, f.code, f.value, f.met)).fetchone()[0])
            elif f.kind == "health":
                db.execute("INSERT INTO fitquest.health_measurements VALUES (%s,%s,%s,%s,%s)",
                           (*args, f.code, f.value, "kg" if f.code == "peso" else "cm"))
            elif f.kind == "achievement":
                if not release:
                    db.execute("INSERT INTO fitquest.achievements(code,title,rules) VALUES (%s,'Ensayo','{}') "
                           "ON CONFLICT DO NOTHING", (f.code,))
                db.execute("INSERT INTO fitquest.user_achievements VALUES (%s,%s,%s)", (f.owner, f.code, f.day))
            elif f.kind == "photo":
                target = str(db.execute("INSERT INTO fitquest.progress_photos(profile_id,day,object_ref,kind) "
                    "VALUES (%s,%s,%s,'reference') RETURNING id", (*args, f.code)).fetchone()[0])
            elif f.kind == "bonus":
                target = f.key
            else:
                raise ValueError("Tipo sin destino")
            for revision in f.revisions():
                db.execute("""INSERT INTO fitquest.entry_revisions(profile_id,entity,record_key,previous_value)
                              VALUES (%s,%s,%s,%s::jsonb)""", revision)
            if f.points is not None:
                matched = [sid for sid, start, end in seasons if start <= f.day <= end]
                if len(matched) != 1:
                    raise ValueError("Temporada no resuelta")
                db.execute("""INSERT INTO fitquest.point_events
                    (season_id,profile_id,day,origin_type,origin_key,rule_key,points)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)""", (matched[0], *args, f.kind, target,
                    rule(f, release), f.points))
            db.execute("INSERT INTO fitquest.migration_records VALUES ('history',%s,%s,%s,%s,now())",
                       (f.key, f.kind, target, f.fingerprint))
            created += 1
        compare(db, facts, release=release)
    return created


def rule(fact, release):
    # Una corrección debe actualizar el movimiento original del diario.
    return "demo" if release and fact.kind == "habit" else "history"


def compare(db, facts, *, release=False):
    local_only(db)
    ledger = {key:(kind, target, fingerprint) for key, kind, target, fingerprint in db.execute(
        "SELECT source_key,destination,record_key,fingerprint FROM fitquest.migration_records WHERE source='history'")}
    if len(ledger) != len(facts) or any(f.key not in ledger or ledger[f.key][0] != f.kind
            or ledger[f.key][2] != f.fingerprint for f in facts):
        raise ValueError("Rastreo inconsistente")

    def check(sql, expected):
        if Counter(db.execute(sql).fetchall()) != Counter(expected):
            raise ValueError("Diferencias de destino")

    actual = Counter((owner, entity, key, json.dumps(value, sort_keys=True)) for owner, entity, key, value in
                     db.execute("SELECT profile_id,entity,record_key,previous_value FROM fitquest.entry_revisions"))
    if actual != Counter(r for f in facts for r in f.revisions()):
        raise ValueError("Historial de revisiones incompleto")
    check("SELECT profile_id,day FROM fitquest.daily_logs", {(f.owner, f.day) for f in facts})
    check("""SELECT id::text,profile_id,day,habit,CASE WHEN jsonb_typeof(value)='number'
             THEN value::numeric END,CASE WHEN jsonb_typeof(value)='string' THEN value #>> '{}' END,met
             FROM fitquest.habit_entries""",
          [(ledger[f.key][1],f.owner,f.day,f.code,f.value if f.kind=="habit" else None,
            f.value if f.kind=="activity" else None,f.met) for f in facts if f.kind in ("habit","activity")])
    check("SELECT profile_id,day,metric,value,unit FROM fitquest.health_measurements",
          [(f.owner,f.day,f.code,f.value,"kg" if f.code=="peso" else "cm") for f in facts if f.kind=="health"])
    check("SELECT id::text,profile_id,day,object_ref,kind FROM fitquest.progress_photos",
          [(ledger[f.key][1],f.owner,f.day,f.code,"reference") for f in facts if f.kind=="photo"])
    check("SELECT profile_id,earned_on,achievement_code FROM fitquest.user_achievements",
          [(f.owner,f.day,f.code) for f in facts if f.kind=="achievement"])
    check("SELECT profile_id,day,origin_type,origin_key,points,rule_key FROM fitquest.point_events",
          [(f.owner,f.day,f.kind,ledger[f.key][1],f.points,rule(f, release)) for f in facts if f.points is not None])
