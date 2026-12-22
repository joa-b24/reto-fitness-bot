"""Presupuesto diario del laboratorio. Comparte el evaluador y el libro de puntos."""
from decimal import Decimal
from psycopg.types.json import Jsonb
from backend.repositories.dev_postgres import InvalidRecord, LIMITS
from .lab_values import number
from .scoring import evaluate

BUDGET = 100
BUILTIN = {"pasos","ejercicio","sesiones","sesion_exterior","rpe","agua","comidas",
           "alimentacion","calorias","proteina","sin_azucar","sueño","calidad_sueño",
           "mood","siesta","duolingo","lectura","celular","dientes","ducha","foto"}


def unpack(rows):
    if rows and "_settings" in rows[-1]:
        return rows[:-1], rows[-1]["_settings"]
    return rows or [], {}


def read(records, lock=False):
    if lock:
        records.db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", ("prefs/"+str(records.uid),))
    row = records.db.execute("SELECT habits FROM fitquest.diary_preferences WHERE profile_id=%s",
                             (records.uid,)).fetchone()
    return unpack(row[0] if row else [])


def store(records, items, meta):
    rows = items + ([{"_settings":meta}] if meta else [])
    records.db.execute("""INSERT INTO fitquest.diary_preferences(profile_id,habits)
        VALUES(%s,%s) ON CONFLICT(profile_id) DO UPDATE SET habits=excluded.habits""",
        (records.uid,Jsonb(rows)))


def overrides(meta, day):
    result = {}
    for start, changes in sorted(meta.get("changes",{}).items()):
        if start <= day.isoformat():
            result.update(changes)
    return result


def rules(records, day, meta=None):
    result = {r["Hábito"].lower(): r for r in records.targets(day)}
    for code, item in overrides(read(records)[1] if meta is None else meta,day).items():
        if not item["points"]:
            result.pop(code,None)
        else:
            result[code] = {**result.get(code,{}),"Meta":item["target"],
                            "Tipo":item["direction"],"Puntos":item["points"]}
    return result


def describe(records,today):
    items,meta=read(records)
    current={k:dict(target=r["Meta"],direction=r["Tipo"],points=r["Puntos"])
             for k,r in rules(records,today,meta).items()}
    current.update(overrides(meta,today))
    bounds=records.db.execute("""SELECT lower(energy)::float,upper(energy)::float,
                  lower(protein)::float,upper(protein)::float,
                  lower(carbs)::float,upper(carbs)::float,lower(fat)::float,upper(fat)::float
                  FROM fitquest.nutrition_targets
                  WHERE profile_id=%s AND validity @> %s::date""",(records.uid,today)).fetchone()
    macros={key:list(bounds[i*2:i*2+2]) for i,key in
            enumerate(("calorias","proteina","carbs","fat"))} if bounds else {}
    return dict(habits=items,rules=current,budget=BUDGET,revision=meta.get("revision",0),macros=macros)


def checked(item):
    target=number(item.get("target"))
    points=number(item.get("points"))
    key=item.get("key")
    if not isinstance(key,str) or item.get("direction") not in ("+","-") or points>BUDGET:
        raise InvalidRecord()
    if Decimal(str(points)).as_tuple().exponent < -2:
        raise InvalidRecord()
    limit=LIMITS.get(key,{})
    if target>limit.get("max",1e9) or (limit.get("integer") and target!=int(target)):
        raise InvalidRecord()
    return dict(target=target,direction=item["direction"],points=points)


def save(records,today,items,body):
    from .diary import Conflict
    db,uid=records.db,records.uid
    db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",(f"{uid}/{today}",))
    old,meta=read(records,lock=True)
    rev=meta.get("revision",0)
    if body.get("revision",rev)!=rev:
        raise Conflict()
    index={h["key"]:h for h in items}
    if any(h["key"] not in index for h in old):
        raise InvalidRecord()
    updates={}
    for item in items:
        if "points" in item:
            updates[item["key"]]=checked(item)
        if type(item.get("archived",False)) is not bool:
            raise InvalidRecord()
        if item.get("archived"):
            updates[item["key"]]=checked({**item,"points":0})
    if "rule" in body:
        r=body["rule"]
        if not isinstance(r,dict) or not isinstance(r.get("key"),str) or r["key"] not in BUILTIN or r["key"] in index:
            raise InvalidRecord()
        if r["key"] in ("sin_azucar","foto","sesion_exterior") and (r.get("target")!=1 or r.get("direction")!="+"):
            raise InvalidRecord()
        updates[r["key"]]=checked(r)
    previous=overrides(meta,today)
    changes={k:v for k,v in updates.items() if v!=previous.get(k)}
    if changes:
        meta.setdefault("changes",{}).setdefault(today.isoformat(),{}).update(changes)
    # Validar también el inicio de cualquier objetivo original con vigencia futura.
    dates=[today]+[r[0] for r in db.execute("""
        SELECT DISTINCT lower(validity) FROM fitquest.habit_targets WHERE profile_id=%s AND lower(validity)>%s
    """,(uid,today))]
    for day in dates:
        if sum(Decimal(str(r["Puntos"])) for r in rules(records,day,meta).values())>BUDGET:
            raise InvalidRecord()
    meta["revision"]=rev+1
    store(records,items,meta)
    if not changes:
        return
    # Solo el día efectivo. Nunca recalcular el historial de días previos.
    active=rules(records,today,meta)
    for code,entry,value in db.execute("""
        SELECT habit,id,value FROM fitquest.habit_entries WHERE profile_id=%s AND day=%s AND habit=ANY(%s)
    """,(uid,today,list(changes))):
        result=evaluate(active[code],value) if code in active else None
        db.execute("UPDATE fitquest.habit_entries SET met=%s WHERE profile_id=%s AND id=%s",
                   (result.met if result else None,uid,entry))
        event(records,today,str(entry),result)
    prior=db.execute("SELECT details->'custom' FROM fitquest.daily_logs WHERE profile_id=%s AND day=%s",
                     (uid,today)).fetchone()
    if prior and prior[0]:
        score_custom(records,today,prior[0],set(changes),active)


def event(records,day,key,result):
    db,uid=records.db,records.uid
    if result is None:
        db.execute("""DELETE FROM fitquest.point_events WHERE profile_id=%s AND day=%s
                      AND origin_type='habit' AND origin_key=%s AND rule_key='demo'""",(uid,day,key))
        return
    if db.execute("""
        INSERT INTO fitquest.point_events(season_id,profile_id,day,origin_type,origin_key,rule_key,points)
        SELECT id,%s,%s,'habit',%s,'demo',%s FROM fitquest.seasons WHERE %s BETWEEN starts_on AND ends_on
        ON CONFLICT(profile_id,origin_type,origin_key,rule_key) DO UPDATE SET points=excluded.points
    """,(uid,day,key,result.points,day)).rowcount!=1:
        raise InvalidRecord()


def score_custom(records,day,values,keys,active=None):
    active=rules(records,day) if active is None else active
    for key in keys:
        if key.startswith("custom-") and key in active:
            val=values.get(key)
            value=len(val) if isinstance(val,list) else val
            result=evaluate(active[key],value) if value is not None else None
            event(records,day,f"{day}:{key}",result)
        elif key.startswith("custom-"):
            event(records,day,f"{day}:{key}",None)
