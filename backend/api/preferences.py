"""Opciones personales y administración para la versión desplegada."""
import re
from flask import abort, g, request
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.repositories.dev_postgres import InvalidRecord
from backend.services.diary import parse_day, Conflict
from backend.services.lab_values import label, identifier, number
from backend.services.training import active_plan


def timeline(records):
    with records.db.cursor(row_factory=dict_row) as cur:
        plans = cur.execute("""SELECT p.id,p.name,min(f.starts_on)::text AS start,
            max(f.ends_on)::text AS "end" FROM fitquest.training_plans p
            LEFT JOIN fitquest.training_phases f ON p.profile_id=f.profile_id AND p.id=f.plan_id AND NOT f.archived
            WHERE p.profile_id=%s GROUP BY p.id,p.name ORDER BY p.name""",(records.uid,)).fetchall()
        picked = active_plan(records)
        return dict(plans=plans,active=picked[0] if picked else None)


def catalog(db):
    with db.cursor(row_factory=dict_row) as cur:
        items=cur.execute("""
            SELECT 'achievement' kind,code id,title,points::float,
              rules->>'descripcion' description,xmin::text version FROM fitquest.achievements
            UNION ALL SELECT kind,code,title,points::float,description,xmin::text
              FROM fitquest.challenges WHERE kind IN ('mini','weekly')
            UNION ALL SELECT kind,id::text,label,NULL,NULL,xmin::text FROM fitquest.reward_catalog
            ORDER BY 1,3""").fetchall()
        jobs=cur.execute("""SELECT kind,weekday,to_char(at_time,'HH24:MI') AS hour,enabled,
            xmin::text version FROM fitquest.publication_schedule ORDER BY kind""").fetchall()
        return dict(items=items,jobs=jobs)


def update(db,data):
    kind=data.get("kind")
    version=data.get("version")
    if not isinstance(version,str):
        raise InvalidRecord()
    if data.get("action")=="schedule":
        weekday,hour,enabled = data.get("weekday"),data.get("hour"),data.get("enabled")
        if (weekday is not None and (type(weekday)!=int or not 0<=weekday<=6)
            or not isinstance(hour,str) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",hour)
            or type(enabled)!=bool or kind not in ("mini","weekly","bingo")):
            raise InvalidRecord()
        changed=db.execute("""UPDATE fitquest.publication_schedule SET weekday=%s,at_time=%s,enabled=%s
            WHERE kind=%s AND xmin::text=%s""",(weekday,hour,enabled,kind,version))
    else:
        title=label(data.get("title"))
        key=label(data.get("id"))
        if kind in ("reward","consequence"):
            changed=db.execute("""UPDATE fitquest.reward_catalog SET label=%s
                WHERE id=%s AND kind=%s AND xmin::text=%s""",(title,identifier(key),kind,version))
        else:
            points=number(data.get("points"))
            desc=data.get("description","")
            if not isinstance(desc,str) or len(desc)>1000 or points>10000 or "\x00" in desc:
                raise InvalidRecord()
            if kind=="achievement":
                changed=db.execute("""UPDATE fitquest.achievements SET title=%s,points=%s,
                    rules=jsonb_set(rules,'{descripcion}',to_jsonb(%s::text))
                    WHERE code=%s AND xmin::text=%s""",(title,points,desc,key,version))
            elif kind in ("weekly","mini"):
                changed=db.execute("""UPDATE fitquest.challenges SET title=%s,points=%s,description=%s
                    WHERE code=%s AND kind=%s AND xmin::text=%s""",(title,points,desc,key,kind,version))
            else:
                raise InvalidRecord()
    if changed.rowcount!=1:
        raise Conflict()


def install(app):
    @app.route("/api/options/<section>",methods=["GET","POST"])
    def manage(section):
        rec=request.environ["fq.records"]
        db,uid=rec.db,rec.uid
        data=request.get_json() if request.method=="POST" else None
        if section=="health" and data is None:
            return [r[0] for r in db.execute("""SELECT jsonb_build_object('day',day,'body',details->'body','labs',details->'labs')
                FROM fitquest.daily_logs WHERE profile_id=%s AND (details ? 'body' OR details ? 'labs')
                ORDER BY day DESC""",(uid,))]
        if section=="admin":
            if g.root.viewing or not db.execute("SELECT 1 FROM fitquest.profiles WHERE id=%s AND role='admin' AND active",(uid,)).fetchone():
                abort(403)
            if data is not None:
                update(db,data)
            return catalog(db)
        if section=="timeline":
            if data is not None:
                if data.get("action")=="create":
                    plan=db.execute("INSERT INTO fitquest.training_plans(profile_id,name) VALUES (%s,%s) RETURNING id",
                                    (uid,label(data.get("name")))).fetchone()[0]
                else:
                    plan=identifier(data.get("id"))
                if not db.execute("""INSERT INTO fitquest.active_training(profile_id,plan_id)
                    SELECT profile_id,id FROM fitquest.training_plans WHERE profile_id=%s AND id=%s
                    ON CONFLICT(profile_id) DO UPDATE SET plan_id=excluded.plan_id""",(uid,plan)).rowcount:
                    raise InvalidRecord()
            return timeline(rec)
        if section=="hard75" and data is not None:
            start=parse_day(data.get("start"))
            active=data.get("active")
            if type(active)!=bool:
                raise InvalidRecord()
            rules = {key:number(data.get(key),0.01) for key in ("calorias","proteina")} if active else {}
            db.execute("""INSERT INTO fitquest.hard75_settings(profile_id,active,starts_on,rules)
                VALUES(%s,%s,%s,%s) ON CONFLICT(profile_id) DO UPDATE
                SET active=excluded.active,starts_on=excluded.starts_on,
                    rules=hard75_settings.rules || excluded.rules""",(uid,active,start,Jsonb(rules)))
            return {"ok":True}
        abort(404)
