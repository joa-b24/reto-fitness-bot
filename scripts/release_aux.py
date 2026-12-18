"""Conversión de hojas auxiliares en el ensayo. Nunca crear puntos derivados."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import re
from zoneinfo import ZoneInfo

from psycopg.types.json import Jsonb

from scripts.history_rehearsal import digest, local_only

START = date(2026, 8, 10)  # CHALLENGE_START de la versión 1.0
END = date(2026, 12, 25)


def plan(db, rows, accounts, counts):
    phases = defaultdict(list)
    for row in rows:
        uid = accounts[row["Usuario"]]
        span = str(row["Semana"]).split("-")
        first, last = int(span[0]), int(span[-1])
        day = row["Dia"].strip().upper()
        if not (1 <= first <= last <= (END-START).days//7+1 and len(span) <= 2
                and len(day)==1 and day in "LMXJVSD"):
            counts["semana_pendiente"] += 1
            continue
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
                VALUES (%s,%s,%s,%s,'libre',%s,'planned')""",(uid,phase,day,minutes,Jsonb(details)))
            counts["sesiones"] += 1


def convert(db, tabs, accounts):
    local_only(db)
    counts = Counter()
    for row in tabs.get("Metas", []):
        uid = accounts[row["Usuario"]]
        adjustment = {k:row[k] for k in ("Condición ajuste","Tipo ajuste","Unidad")}
        db.execute("""INSERT INTO fitquest.habit_targets
          (profile_id,habit,validity,direction,target,points,anti_target,penalty_unit,penalty_rate,adjustment)
          VALUES (%s,%s,'[2026-01-01,2027-01-01)',%s,%s,%s,%s,%s,%s,%s)""",
          (uid,row["Hábito"].strip().lower(),row["Tipo"],row["Meta"],row["Puntos"],
           None if row["Antimeta"]=="" else row["Antimeta"],row["PenaltyUnit"] or None,
           None if row["PenaltyPerUnit"]=="" else row["PenaltyPerUnit"],Jsonb(adjustment)))
        counts["metas"] += 1
    if db.execute("""SELECT FROM fitquest.habit_targets GROUP BY profile_id
                     HAVING sum(points)>100 OR min(points)<0""").fetchone():
        raise ValueError("Presupuesto diario no válido")
    for row in tabs.get("Visión", []):
        tile = dict(tipo=row["Tipo"], titulo=row["Título"], texto=row["Texto"],
                    autor=row["Autor"], color=row["Color"])
        if row["URL"]:
            tile["reference"] = digest(row["URL"])
            counts["imagenes_sin_archivo"] += 1
        db.execute("INSERT INTO fitquest.vision_items(profile_id,kind,content) VALUES (%s,%s,%s)",
                   (accounts[row["Usuario"]],tile["tipo"],Jsonb(tile)))
        counts["vision"] += 1
    for row in tabs.get("Checkpoints", []):
        uid = accounts.get(row["Usuario"])
        if uid is None and (row["Usuario"] or row["PesoMeta"]!=""):
            counts["hitos_sin_mapa"] += 1
            continue
        when = date(1899,12,30)+timedelta(days=row["Fecha"])
        details = {k:row[k] for k in ("Semana","Corto","Ícono","PesoMeta")}
        db.execute("""INSERT INTO fitquest.checkpoints(season_id,profile_id,due_on,title,details)
            VALUES ((SELECT id FROM fitquest.seasons WHERE %s BETWEEN starts_on AND ends_on),%s,%s,%s,%s)""",
            (when,uid,when,row["Título"],Jsonb(details)))
        counts["hitos"] += 1
    plan(db,tabs.get("Plan",[]),accounts,counts)
    if db.execute("""SELECT FROM fitquest.training_phases a JOIN fitquest.training_phases b
                     ON a.profile_id=b.profile_id AND a.id<b.id AND a.starts_on<=b.ends_on
                     AND a.ends_on>=b.starts_on""").fetchone():
        raise ValueError("Fases históricas solapadas")
    zone = ZoneInfo("America/Mexico_City")
    for row in tabs.get("RetosHistóricos", []):
        first, last = [datetime.fromisoformat(row[k]).replace(tzinfo=zone)
                       for k in ("Fecha lanzamiento","Fecha fin válida")]
        if row["Tipo"].lower()=="bingo":
            # No reinterpretar una referencia a un mini reto como un tablero de 16.
            counts["bingo_sin_tablero"] += 1
            continue
        if last >= datetime.now(zone):
            counts["retos_vigentes"] += 1
            continue
        db.execute("""INSERT INTO fitquest.challenge_instances
            (season_id,challenge_code,starts_at,ends_at,points,source_key)
            VALUES ((SELECT id FROM fitquest.seasons WHERE %s BETWEEN starts_on AND ends_on),
                    %s,%s,%s,%s,%s)""",
            (first.date(), row["ID reto"],first,last,row["Puntos"],"legacy:"+digest(row)))
        counts["retos_archivados"] += 1
    return dict(counts)
