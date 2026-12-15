"""Comandos 2.0 sin dependencia de Sheets ni conexión de red al importar."""
from dataclasses import dataclass
from datetime import timedelta
from io import BytesIO
import re
from textwrap import wrap
from uuid import uuid5, NAMESPACE_URL

from PIL import Image, ImageDraw, ImageFont

from backend.repositories.dev_postgres import InvalidRecord
from . import competition, daily_goals, diary_details, training
from .discord_link import _linked, issue_code

HELP = """FitQuest · Envía !vincular por privado y canjea el código en Perfil → Configuración.
Registro privado por líneas: pasos: 8000, agua: 2 L, ejercicio: 30 min. Para otro día añade una línea fecha: AAAA-MM-DD.
!ranking · !total_ranking · !stats · !resumen · !logros · !sugerencias · !subirmeta hábito
Mini-reto completado, ID · Reto semanal completado, ID · BINGO clave 1 2 3 4
Administración: !mini_reto · !reto_semanal · !bingo · !finsemana"""
UNITS = {"agua":"l","pasos":"pasos","ejercicio":"min","calorias":"kcal","sueño":"h",
         "duolingo":"xp","lectura":"min","celular":"h","dientes":"veces","ducha":"veces",
         "peso":"kg","cintura":"cm","proteina":"g"}
PUBLICATIONS = {"!mini_reto":"mini", "!reto_semanal":"weekly", "!bingo":"bingo"}


@dataclass
class Reply:
    text: str
    image: bytes | None = None
    channel: str | None = None


def bingo_png(cells):
    if len(cells)!=16:
        raise InvalidRecord()
    image = Image.new("RGB",(960,840),"#171529")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=18)
    draw.text((30,20),"FITQUEST   /   BINGO     +20 pts",font=ImageFont.load_default(size=28))
    for index,title in enumerate(cells):
        x,y = 20+230*(index%4),75+190*(index//4)
        draw.rounded_rectangle((x,y,x+218,y+177),radius=14,fill="#302b4c")
        draw.text((x+14,y+12),str(index+1),font=font,fill="#bcadff")
        draw.multiline_text((x+14,y+42),"\n".join(wrap(title,18,max_lines=5)),font=font,spacing=6)
    buf=BytesIO()
    image.save(buf,format="PNG")
    return buf.getvalue()


def publish(registry,kind,instant):
    refs=competition.publish(registry,kind,instant)
    if kind=="bingo":
        key=registry.execute("SELECT code FROM fitquest.bingo_boards WHERE instance_id=%s",(refs[0],)).fetchone()[0]
        cells=[r[0] for r in registry.execute("""SELECT condition->>'title' FROM fitquest.bingo_cells
            WHERE instance_id=%s ORDER BY position""",(refs[0],))]
        return Reply(f"BINGO {key} · Marca una línea en Más o escribe BINGO {key} y cuatro números.",
                     bingo_png(cells),"retos")
    lines = ["Mini-reto" if kind=="mini" else "Retos semanales"]
    for ref in refs:
        code,title,desc,pts=registry.execute("""SELECT c.code,c.title,c.description,i.points
            FROM fitquest.challenge_instances i JOIN fitquest.challenges c ON c.code=i.challenge_code
            WHERE i.id=%s""",(ref,)).fetchone()
        lines.append(f"{code} · {title} · {pts} pts · {desc or ''}")
    return Reply("\n".join(lines),channel="retos")


def ranking(db,day,annual=False,viewer=None):
    start=day-timedelta(days=day.weekday())
    rows=db.execute("""SELECT p.display_name,coalesce(sum(e.points),0) AS points
        FROM fitquest.season_participants sp JOIN fitquest.profiles p ON p.id=sp.profile_id AND p.active
        JOIN fitquest.seasons s ON s.id=sp.season_id
        LEFT JOIN fitquest.point_events e ON e.profile_id=p.id AND e.season_id=s.id AND e.day BETWEEN %s AND %s
        WHERE s.starts_on<=%s AND s.ends_on>=%s AND (%s::uuid IS NULL OR EXISTS (
          SELECT FROM fitquest.season_participants me WHERE me.season_id=s.id AND me.profile_id=%s))
        GROUP BY p.id,p.display_name ORDER BY points DESC,p.display_name,p.id""",
        (day if annual else start,day,day,day if annual else start,viewer,viewer)).fetchall() if not annual else db.execute("""
        SELECT p.display_name,t.points FROM fitquest.competition_totals t JOIN fitquest.profiles p
        ON p.id=t.profile_id AND p.active JOIN fitquest.seasons s ON s.id=t.season_id
        JOIN fitquest.season_participants me ON me.season_id=s.id AND me.profile_id=%s
        WHERE t.period_id IS NULL AND %s BETWEEN s.starts_on AND s.ends_on
        ORDER BY t.points DESC,p.display_name,p.id""",(viewer,day)).fetchall()
    return "\n".join([("Anual" if annual else "Semanal")]+
                      [f"{i}. {name} · {pts} pts" for i,(name,pts) in enumerate(rows,1)])


def close(registry,day):
    monday=day-timedelta(days=day.weekday()+7)
    competition.close_week(registry,monday)
    rows=registry.execute("""SELECT p.display_name,c.label FROM fitquest.reward_assignments a
        JOIN fitquest.profiles p ON p.id=a.profile_id JOIN fitquest.reward_catalog c ON c.id=a.reward_id
        WHERE a.source_key IN (%s,%s) ORDER BY c.kind DESC""",
        (f"week:{monday}:reward",f"week:{monday}:consequence")).fetchall()
    return Reply(ranking(registry,monday+timedelta(days=6))+"\n"+
                 "\n".join(f"{name} · {label}" for name,label in rows),channel="retos")


def parse_record(text,today):
    day=today
    changes={}
    seen=set()
    for line in text.lower().splitlines():
        if not line.strip():
            continue
        key,_,value=re.sub(r"\(.*?\)","",line).partition(":")
        key,value=key.strip(),value.strip()
        if key in seen:
            raise InvalidRecord()
        seen.add(key)
        if key=="fecha":
            day=diary_details.parse_day(value)
            continue
        if key not in UNITS:
            raise InvalidRecord()
        raw=value.removesuffix(UNITS[key]).strip().replace(",",".")
        if not re.fullmatch(r"[0-9]{1,8}(?:[.][0-9]{1,4})?",raw):
            raise InvalidRecord()
        val=float(raw)
        changes[key]=int(val) if val.is_integer() else val
    if not changes or day>today:
        raise InvalidRecord()
    return day,changes


def log_message(rec,today,text,message_id):
    day,changes=parse_record(text,today)
    minutes=changes.pop("ejercicio",None)
    rec.db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",(f"plan/{rec.uid}",))
    rec.db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",(f"{rec.uid}/{day}",))
    before=diary_details.load(rec,day)
    if changes:
        diary_details.journal(rec,today,day.isoformat(),dict(version=before["version"],changes=changes))
    if minutes is not None:
        training.change(rec,day,today,dict(action="complete",activity="libre",minutes=minutes,
            execution=uuid5(NAMESPACE_URL,f"discord:{message_id}"),rpe=None,outdoors=False),duration_only=True)
        competition.unlock(rec,today)
    return Reply(f"Registro guardado · {day} · "+summary(rec,day))


def summary(rec,day,weekly=False):
    start=day-timedelta(days=day.weekday()) if weekly else day
    points=rec.db.execute("""SELECT coalesce(sum(points),0) FROM fitquest.point_events
        WHERE profile_id=%s AND day BETWEEN %s AND %s""",(rec.uid,start,day)).fetchone()[0]
    done,total=rec.db.execute("""SELECT count(*) FILTER (WHERE met), count(met)
        FROM fitquest.habit_entries WHERE profile_id=%s AND day BETWEEN %s AND %s""",
        (rec.uid,start,day)).fetchone()
    return f"{points} pts · {done}/{total} hábitos cumplidos"


def finish_challenge(rec,today,text):
    key=None
    cells=None
    if text.startswith("bingo "):
        _,key,*positions=text.split()
        if positions and not all(p.isdecimal() and len(p)<=2 for p in positions):
            raise InvalidRecord()
        cells=[int(p)-1 for p in positions]
        kind="bingo"
    else:
        kind="weekly" if text.startswith("reto semanal") else "mini"
        key=text.partition(",")[2].strip()
    rows=rec.db.execute("""SELECT i.id,i.points FROM fitquest.challenge_instances i
        JOIN fitquest.challenges c ON i.challenge_code=c.code
        LEFT JOIN fitquest.bingo_boards b ON b.instance_id=i.id
        JOIN fitquest.season_participants p ON p.season_id=i.season_id
        WHERE p.profile_id=%s AND c.kind=%s AND lower(coalesce(b.code,c.code))=%s
        AND now() BETWEEN i.starts_at AND i.ends_at""",(rec.uid,kind,key)).fetchall()
    if len(rows)!=1 or not competition.claim(rec.db,rec.uid,rows[0][0],key,cells):
        return Reply("Revisa la vigencia, la línea del bingo o si ya lo registraste.")
    competition.unlock(rec,today)
    return Reply(f"Reto completado · {rows[0][1]} pts")


def suggestions(rec,today,config):
    entries=rec.get_all_records()
    for habit,rule in daily_goals.rules(rec,today).items():
        if habit not in config:
            continue
        kind,condition=config[habit]
        rows=[r for r in entries if r["Hábito"].lower()==habit]
        if not rows:
            continue
        met=[r["Cumplido"]==1 for r in rows]
        if ((kind=="racha" and len(rows)>=condition>0 and all(met[-int(condition):]))
            or (kind=="efectividad" and 100*sum(met)/len(rows)>=condition)
            or (kind=="valor" and sum(float(r["Valor"]) for r in rows)/len(rows)>=rule["Meta"]*condition)):
            yield habit


def command(registry,db,author_id,message_id,content,private,adjustments=None):
    text=content.strip().lower()
    if not text:
        return
    cmd=text.split()[0]
    if cmd=="!help":
        return Reply(HELP)
    if cmd=="!vincular":
        return Reply("Código privado · 5 minutos · "+issue_code(registry,author_id) if private
                     else "Envía !vincular por mensaje privado.")
    with _linked(registry,db,author_id) as (rec,today):
        if cmd in PUBLICATIONS or cmd=="!finsemana":
            if registry.execute("SELECT role FROM fitquest.profiles WHERE id=%s",(rec.uid,)).fetchone()!=("admin",):
                raise PermissionError()
            if cmd=="!finsemana":
                return close(registry,today)
            return publish(registry,PUBLICATIONS[cmd],registry.execute("SELECT now()").fetchone()[0])
        if cmd in ("!ranking","!total_ranking"):
            return Reply(ranking(registry,today,cmd=="!total_ranking",rec.uid))
        if cmd in ("!stats","!resumen"):
            return Reply(summary(rec,today,cmd=="!resumen"))
        if cmd=="!logros":
            competition.unlock(rec,today)
            titles=[r[0] for r in db.execute("""SELECT title FROM fitquest.achievements a
                JOIN fitquest.user_achievements u ON u.achievement_code=a.code
                WHERE u.profile_id=%s ORDER BY u.earned_on DESC""",(rec.uid,))]
            return Reply("Logros · "+(", ".join(titles) or "Aún sin desbloqueos"))
        if cmd in ("!subirmeta","!sugerencias"):
            rules=adjustments if adjustments is not None else registry.execute(
                "SELECT settings->'adjustments' FROM fitquest.profiles WHERE id=%s",(rec.uid,)).fetchone()[0] or {}
            available=list(suggestions(rec,today,rules))
            if cmd=="!sugerencias":
                return Reply("Sugerencias · "+(", ".join(available) or "Sin ajustes pendientes"))
            habit=text.partition(" ")[2].strip()
            if habit not in available:
                return Reply("Sin ajuste disponible para ese hábito.")
            rev=daily_goals.describe(rec,today)["revision"]
            target=competition.raise_target(rec,today,habit,*rules[habit],rev)
            return Reply(f"Nueva meta · {target} · +10 pts")
        if text.startswith(("reto semanal completado,","mini-reto completado,","bingo ")):
            return finish_challenge(rec,today,text)
        if ":" in text:
            if not private and any(k in text for k in ("peso:", "cintura:")):
                return Reply("Usa un mensaje privado para registrar Salud.")
            return log_message(rec,today,text,message_id)
        return Reply(HELP)
