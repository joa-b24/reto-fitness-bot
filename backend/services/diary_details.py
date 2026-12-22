"""Campos privados por día y preferencias de registro y metas diarias."""
from psycopg.types.json import Jsonb

from backend.repositories.dev_postgres import InvalidRecord, LIMITS
from . import nutrition, daily_goals
from .diary import Conflict, patch_day, parse_day
from .lab_values import identifier, label, number, log_day

BASE = {"duolingo","lectura","celular","ducha","dientes"}
BODY = {"fatMass","bodyFat","obesity","bone","water","visceral","age","score","protein"}


def preferences(records):
    return daily_goals.read(records)[0]


def configure(records, items, today, body):
    if not isinstance(items,list) or len(items)>60:
        raise InvalidRecord()
    seen = set()
    for item in items:
        if not isinstance(item,dict):
            raise InvalidRecord()
        if set(item)-{"key","name","category","style","target","direction","unit","icon","options","points","archived"}:
            raise InvalidRecord()
        key = label(item.get("key"))
        if key!=item["key"]:
            raise InvalidRecord()
        if key in seen or (key not in BASE and not (key.startswith("custom-") and len(key)==43)):
            raise InvalidRecord()
        if key not in BASE:
            identifier(key[7:])
        if item.get("icon") not in ("headphones","book-open","phone-off","star","shower","pill","heart","sun","brain"):
            raise InvalidRecord()
        seen.add(key)
        for field in ("name","unit","category","icon"):
            label(item.get(field))
        target = number(item.get("target"))
        rule = LIMITS.get(key,{})
        if target > rule.get("max",1e9) or (rule.get("integer") and target != int(target)):
            raise InvalidRecord()
        if item.get("direction") not in ("+","-") or item.get("style") not in ("number","slider","buttons","multi","binary"):
            raise InvalidRecord()
        if item["style"]=="binary" and (target!=1 or item["direction"]!="+" or key in BASE):
            raise InvalidRecord()
        options = item.get("options",[])
        if not isinstance(options,list) or len(options)>30 or any(label(x)!=x for x in options):
            raise InvalidRecord()
        if item["style"]=="multi" and (not options or len(options)!=len(set(options))
                                    or len(options)>rule.get("max",30) or target>len(options)):
            raise InvalidRecord()
        if item["style"]=="buttons" and (target>29 or target!=int(target)):
            raise InvalidRecord()
    daily_goals.save(records,today,items,body)


def load(records, day, *, compact=False):
    db, uid = records.db, records.uid
    row = db.execute("""
        SELECT d.details,
               (SELECT jsonb_object_agg(metric,value) FROM (
                   SELECT DISTINCT ON (metric) metric,value FROM fitquest.health_measurements
                   WHERE profile_id=%s AND day<%s ORDER BY metric,day DESC) prev),
               (SELECT jsonb_agg(jsonb_build_object('day',day,'body',details->'body','labs',details->'labs')
                    ORDER BY day DESC) FROM fitquest.daily_logs WHERE profile_id=%s AND NOT %s
                    AND (details ? 'body' OR details ? 'labs')),
               (SELECT jsonb_object_agg(habit,target) FROM fitquest.habit_targets
                    WHERE profile_id=%s AND validity @> %s::date),
               d.updated_at, prefs.habits,
               (SELECT jsonb_object_agg(code, v) FROM (
                   SELECT habit AS code, value AS v FROM fitquest.habit_entries WHERE profile_id=%s AND day=%s
                   UNION ALL SELECT metric,to_jsonb(value) FROM fitquest.health_measurements
                   WHERE profile_id=%s AND day=%s) vals),
               EXISTS (SELECT FROM fitquest.meal_entries WHERE profile_id=p.id AND day=d.day
                       AND consumed AND snapshot->>'id' IS NOT NULL)
        FROM fitquest.profiles p
        LEFT JOIN fitquest.daily_logs d ON d.profile_id=p.id AND d.day=%s
        LEFT JOIN fitquest.diary_preferences prefs ON prefs.profile_id=p.id
        WHERE p.id=%s
    """,(uid,day,uid,compact,uid,day,uid,day,uid,day,day,uid)).fetchone()
    result = dict(day=day.isoformat(), version=row[4].isoformat() if row[4] else None, values=row[6] or {})
    result["values"].update(row[0] or {})
    values = result["values"]
    if not row[7] and "extra" not in values:
        manual = {k:values[c] for k,c in (("energy","calorias"),("protein","proteina")) if c in values}
        if manual:
            values["extra"] = manual
    habits,meta=daily_goals.unpack(row[5])
    targets=row[3] or {}
    targets.update({k:v["target"] for k,v in daily_goals.overrides(meta,day).items()})
    result.update(previous=row[1] or {},history=row[2] or [],targets=targets,habits=habits)
    return result


def journal(records, today, day, data=None, *, compact=False):
    """Única entrada al diario interactivo de la web y del canal vinculado."""
    day = parse_day(day)
    if day > today:
        raise InvalidRecord()
    if data is None:
        return load(records, day, compact=compact)
    if "version" not in data:
        raise Conflict()
    result = save(records, day, today, data)
    from .competition import unlock
    result["earned"] = unlock(records, today)
    return result


def save(records, day, today, data):
    db, uid = records.db, records.uid
    raw = data.get("changes")
    if not isinstance(raw,dict) or not raw or day>today:
        raise InvalidRecord()
    changes = raw.copy()
    db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{uid}/{day}",))
    stamp = db.execute("SELECT updated_at,details FROM fitquest.daily_logs WHERE profile_id=%s AND day=%s",
                       (uid,day)).fetchone()
    if data["version"]!=(stamp[0].isoformat() if stamp else None):
        raise Conflict()
    new = {key:changes.pop(key) for key in ("body","labs","custom","extra","overrides") if key in changes}
    prior = stamp[1] if stamp else {}
    for k,v in new.items():
        if k=="labs":
            if not isinstance(v,list) or len(v)>60:
                raise InvalidRecord()
            for line in v:
                if not isinstance(line,dict):
                    raise InvalidRecord()
                label(line.get("name"))
                label(line.get("unit"))
                number(line.get("value"))
        elif not isinstance(v,dict):
            raise InvalidRecord()
        elif k=="custom":
            configured = {x["key"]:x for x in preferences(records)}
            for code in prior.get("custom", {}).keys() - v.keys():
                if code in BASE and configured.get(code, {}).get("style") == "multi":
                    changes[code] = None
            for code,val in list(v.items()):
                if code in prior.get("custom",{}) and val == prior["custom"][code]:
                    continue  # conservar valores históricos aunque se haya cambiado el control
                cfg = configured.get(code)
                if not cfg or cfg.get("archived"):
                    raise InvalidRecord()
                if cfg["style"]=="multi":
                    if not isinstance(val,list) or any(x not in cfg["options"] for x in val) or len(val)!=len(set(val)):
                        raise InvalidRecord()
                    if not val:
                        del v[code]
                    if code in BASE:
                        changes[code] = len(val) or None
                elif code not in BASE:
                    if cfg["style"]=="binary" and number(val) not in (0,1):
                        raise InvalidRecord()
                    number(val)
                else:
                    raise InvalidRecord()
        else:
            for key,val in v.items():
                if key not in (BODY if k=="body" else nutrition.NUTRIENTS):
                    raise InvalidRecord()
                if key=="obesity" and isinstance(val,str):
                    label(val)
                else:
                    number(val)
    if changes.get("sueño", False) is None:
        changes["calidad_sueño"] = None
    slots = changes.pop("slots",{})
    if not isinstance(slots,dict) or len(slots)>12:
        raise InvalidRecord()
    if {"calorias","proteina"} & changes.keys():
        if slots or "extra" in new or "overrides" in new or prior.get("overrides") or db.execute(
                "SELECT 1 FROM fitquest.meal_entries WHERE profile_id=%s AND day=%s AND consumed", (uid,day)).fetchone():
            raise InvalidRecord()
        extra = load(records,day)["values"].get("extra",{})
        for key,code in (("energy","calorias"),("protein","proteina")):
            if code in changes:
                value = changes.pop(code)
                if value is None:
                    extra.pop(key,None)
                else:
                    extra[key] = number(value)
        new["extra"] = extra
    if (slots or "overrides" in new) and "extra" not in new and "extra" not in prior and stamp:
        new["extra"] = load(records,day)["values"].get("extra",{})
    if new or slots:
        log_day(db,uid,day,today)
        db.execute("""UPDATE fitquest.daily_logs SET details=details || %s,updated_at=clock_timestamp()
                      WHERE profile_id=%s AND day=%s""",(Jsonb(new),uid,day))
    if "custom" in new:
        before=prior.get("custom",{})
        keys={k for k in before.keys() | new["custom"].keys() if before.get(k)!=new["custom"].get(k)}
        daily_goals.score_custom(records,day,new["custom"],keys)
    recipes = nutrition.menu(records) if slots else []
    for slot,recipe in slots.items():
        if recipe is not None and (not isinstance(recipe,str) or not recipe):
            raise InvalidRecord()
        nutrition.save(records,today,dict(action="consume",day=day.isoformat(),slot=slot,
                       id=None if recipe=="marked" else recipe,marked=recipe=="marked"),defer=True,recipes=recipes)
    if slots or "extra" in new or "overrides" in new:
        changes.update(nutrition.totals(db,uid,day))
    if changes:
        if changes.keys() & {"ejercicio","sesiones","rpe","tipo_ejercicio","sesion_exterior"} or "comidas" in raw:
            raise InvalidRecord()
        patch_day(records,day,today,changes,data["version"],derived="meals" if slots or new else None)
    return load(records,day)
