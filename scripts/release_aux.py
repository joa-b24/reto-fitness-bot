"""Conversión de hojas auxiliares en el ensayo. Nunca crear puntos derivados."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import re
from zoneinfo import ZoneInfo

from psycopg.types.json import Jsonb

from scripts.history_rehearsal import digest, local_only

START = date(2026, 8, 10)  # CHALLENGE_START de la versión 1.0
END = date(2026, 12, 25)


def weeks(row):
    value = row["Semana"]
    if type(value) is int and value > 1000:
        # Solo las dos conversiones de rangos verificadas en Plan de 1.0.
        span = {(1,46113):(1,4), (3,46302):(7,10)}.get((row["Fase"],value))
        if not span:
            raise ValueError("Fecha en lugar de semana sin equivalencia")
        return span
    if not re.fullmatch(r"[0-9]{1,2}(-[0-9]{1,2})?", str(value)):
        raise ValueError("Semana no reconocida")
    span = str(value).split("-")
    return int(span[0]), int(span[-1])


def plan(db, rows, accounts, counts):
    phases = defaultdict(list)
    for row in rows:
        uid = accounts[row["Usuario"]]
        first, last = weeks(row)
        if type(row["Semana"]) is int and row["Semana"]>1000:
            counts["semanas_recuperadas"] += 1
        day = row["Dia"].strip().upper()
        if not (1 <= first <= last <= (END-START).days//7+1
                and len(day)==1 and day in "LMXJVSD"):
            raise ValueError("Día fuera del calendario")
        minutes = re.fullmatch(r"(\d+) min",row["Duracion"].strip(),re.I)
        for week in range(first,last+1):
            when = START + timedelta(days=(week-1)*7+"LMXJVSD".index(day))
            if when > END:
                counts["fuera_plan"] += 1
                continue
            phases[uid,row["Fase"],row["TituloFase"]].append(
                (when,int(minutes[1]) if minutes else None,row))
    plans = {}
    for (uid, pos, title), items in phases.items():
        if uid not in plans:
            plans[uid] = db.execute("""INSERT INTO fitquest.training_plans(profile_id,name)
                VALUES (%s,'Plan 2026') RETURNING id""",(uid,)).fetchone()[0]
        dates = [item[0] for item in items]
        phase = db.execute("""INSERT INTO fitquest.training_phases
            (profile_id,plan_id,position,title,starts_on,ends_on)
            VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
            (uid,plans[uid],pos,title,min(dates),max(dates))).fetchone()[0]
        for day,minutes,row in items:
            details = dict(title=row["Titulo"], tags=row["Tags"], description=row["Descripcion"],
                           original_type=row["Tipo"], original_duration=row["Duracion"])
            db.execute("""INSERT INTO fitquest.planned_sessions
                (profile_id,phase_id,day,minutes,activity,details,status)
                VALUES (%s,%s,%s,%s,%s,%s,'planned')""",(uid,phase,day,minutes,row["Tipo"].strip().lower(),Jsonb(details)))
            counts["sesiones"] += 1


def convert(db, tabs, accounts):
    local_only(db)
    counts = Counter()
    for row in tabs.get("Rachas",[]):
        payload = {k:v for k,v in row.items() if k!="Usuario"}
        db.execute("INSERT INTO fitquest.legacy_archive VALUES ('streak',%s,%s,%s)",
                   (digest(row),accounts[row["Usuario"]],Jsonb(payload)))
    adjustments = defaultdict(dict)
    for row in tabs.get("Metas", []):
        uid = accounts[row["Usuario"]]
        adjustment = {k:row[k] for k in ("Condición ajuste","Tipo ajuste","Unidad")}
        db.execute("""INSERT INTO fitquest.habit_targets
          (profile_id,habit,validity,direction,target,points,anti_target,penalty_unit,penalty_rate,adjustment)
          VALUES (%s,%s,'[2026-01-01,2028-01-01)',%s,%s,%s,%s,%s,%s,%s)""",
          (uid,row["Hábito"].strip().lower(),row["Tipo"],row["Meta"],row["Puntos"],
           None if row["Antimeta"]=="" else row["Antimeta"],row["PenaltyUnit"] or None,
           None if row["PenaltyPerUnit"]=="" else row["PenaltyPerUnit"],Jsonb(adjustment)))
        if row["Tipo ajuste"]:
            mode = row["Tipo ajuste"].strip().lower()
            condition = row["Condición ajuste"]
            if mode not in ("racha","valor","efectividad") or not isinstance(condition,(int,float)) or condition<=0:
                raise ValueError("Regla de ajuste no válida")
            adjustments[uid][row["Hábito"].strip().lower()] = [mode,condition]
            counts["ajustes"] += 1
        counts["metas"] += 1
    for uid, rules in adjustments.items():
        if not db.execute("""UPDATE fitquest.profiles SET settings=settings || %s
                             WHERE id=%s AND NOT settings ? 'adjustments'""",
                          (Jsonb({"adjustments":rules}),uid)).rowcount:
            raise ValueError("Conflicto de ajustes")
    if db.execute("""SELECT 1 FROM fitquest.habit_targets GROUP BY profile_id
                     HAVING sum(points)>100 OR min(points)<0""").fetchone():
        raise ValueError("Presupuesto diario no válido")
    for row in tabs.get("Visión", []):
        tile = dict(tipo=row["Tipo"], titulo=row["Título"], texto=row["Texto"],
                    autor=row["Autor"], color=row["Color"])
        if row["URL"]:
            tile["reference"] = digest(row["URL"])
            counts["referencias_vision"] += 1
        db.execute("INSERT INTO fitquest.vision_items(profile_id,kind,content) VALUES (%s,%s,%s)",
                   (accounts[row["Usuario"]],tile["tipo"],Jsonb(tile)))
        counts["vision"] += 1
    for row in tabs.get("Checkpoints", []):
        uid = accounts.get(row["Usuario"])
        if uid is None and (row["Usuario"] or row["PesoMeta"]!=""):
            payload = {k:v for k,v in row.items() if k!="Usuario"}
            payload["identity_hash"] = digest(row["Usuario"])
            db.execute("INSERT INTO fitquest.legacy_archive VALUES ('checkpoint',%s,NULL,%s)",
                       (digest(row),Jsonb(payload)))
            counts["hitos_sin_mapa"] += 1
            continue
        when = date(1899,12,30)+timedelta(days=row["Fecha"])
        details = {k:row[k] for k in ("Semana","Corto","Ícono","PesoMeta")}
        db.execute("""INSERT INTO fitquest.checkpoints(season_id,profile_id,due_on,title,details)
            VALUES ((SELECT id FROM fitquest.seasons WHERE %s BETWEEN starts_on AND ends_on),%s,%s,%s,%s)""",
            (when,uid,when,row["Título"],Jsonb(details)))
        counts["hitos"] += 1
    plan(db,tabs.get("Plan",[]),accounts,counts)
    if db.execute("""SELECT 1 FROM fitquest.training_phases a JOIN fitquest.training_phases b
                     ON a.profile_id=b.profile_id AND a.id<b.id AND a.starts_on<=b.ends_on
                     AND a.ends_on>=b.starts_on""").fetchone():
        raise ValueError("Fases históricas solapadas")
    zone = ZoneInfo("America/Mexico_City")
    for row in tabs.get("RetosHistóricos", []):
        first, last = [datetime.fromisoformat(row[k]).replace(tzinfo=zone)
                       for k in ("Fecha lanzamiento","Fecha fin válida")]
        if last >= datetime.now(zone):
            counts["retos_vigentes"] += 1
            continue
        code = row["ID reto"]
        if row["Tipo"].lower()=="bingo":
            code = "legacy-bingo"
            db.execute("""INSERT INTO fitquest.challenges(code,kind,title,points)
                          VALUES ('legacy-bingo','bingo','Bingo histórico',0) ON CONFLICT DO NOTHING""")
            db.execute("INSERT INTO fitquest.legacy_archive VALUES ('bingo',%s,NULL,%s)",
                       (digest(row),Jsonb({k:v for k,v in row.items() if k!="Clave bingo"})))
            counts["bingo_archivado"] += 1
        db.execute("""INSERT INTO fitquest.challenge_instances
            (season_id,challenge_code,starts_at,ends_at,points,source_key)
            VALUES ((SELECT id FROM fitquest.seasons WHERE %s BETWEEN starts_on AND ends_on),
                    %s,%s,%s,%s,%s)""",
            (first.date(), code,first,last,row["Puntos"],"legacy:"+digest(row)))
        counts["retos_archivados"] += 1
    return dict(counts)
