"""Metas personales. No escribe eventos de puntuación."""
from datetime import timedelta
from uuid import uuid4

from psycopg.rows import dict_row
from backend.repositories.dev_postgres import InvalidRecord
from .diary import parse_day
from .lab_values import identifier, label, number, log_day

KINDS = ("ascending","descending","cumulative","steps","frequency")


def progress(goal, history, steps, today):
    initial, target = goal["initial"], goal["target"]
    kind = goal["kind"]
    if kind == "steps":
        current = sum(bool(step["done"]) for step in steps)
        target = len(steps)
    elif kind == "frequency":
        start = goal["start"]
        days = goal["days"]
        begin = start + timedelta(days=((today-start).days//days)*days)
        current = len({entry["day"] for entry in history if begin<=entry["day"]<=today})
    elif kind == "cumulative":
        current = initial + sum(entry["value"] for entry in history)
    else:
        current = history[-1]["value"] if history else initial
    pct = 100*(current-initial)/(target-initial) if target != initial else 0
    return current, round(max(0,min(100,pct)),2)


def list_goals(records, today):
    with records.db.cursor(row_factory=dict_row) as cur:
        goals = cur.execute("""
            SELECT g.id,g.name,g.kind,g.unit,g.state,g.shared,g.starts_on AS start,
                coalesce(g.initial_value,0)::float AS initial,g.target::float AS target,
                g.deadline,extract(day FROM g.frequency_period)::int AS days,gg.label AS group_name
            FROM fitquest.goals g LEFT JOIN fitquest.goal_groups gg
              ON gg.profile_id=g.profile_id AND gg.id=g.group_id
            WHERE g.profile_id=%s ORDER BY gg.label,g.name
        """,(records.uid,)).fetchall()
        for g in goals:
            args = records.uid,g["id"]
            history = cur.execute("SELECT day,value::float,notes FROM fitquest.goal_entries "
                                  "WHERE profile_id=%s AND goal_id=%s ORDER BY day,recorded_at,id",args).fetchall()
            steps = cur.execute("SELECT position,label,completed_on::text AS done FROM fitquest.goal_steps "
                                "WHERE profile_id=%s AND goal_id=%s ORDER BY position",args).fetchall()
            g["current"],g["percentage"] = progress(g,history,steps,today)
            g["start"] = g["start"].isoformat()
            g["deadline"] = g["deadline"].isoformat() if g["deadline"] else None
            for entry in history:
                entry["day"] = entry["day"].isoformat()
            g["history"],g["steps"] = history,steps
            g["links"] = [str(row["instance_id"]) for row in cur.execute(
                "SELECT instance_id FROM fitquest.goal_challenges WHERE profile_id=%s AND goal_id=%s",args)]
        shared = cur.execute("SELECT * FROM fitquest.dev_shared_goals() ORDER BY title").fetchall()
    return {"goals":goals,"shared":shared}


def update(records, today, body):
    db, uid = records.db, records.uid
    if body.get("points",0)!=0:
        raise InvalidRecord()
    action = body.get("action")
    if action=="create":
        kind = body.get("kind")
        start = parse_day(body.get("start"))
        deadline = parse_day(body["deadline"]) if body.get("deadline") else None
        if kind not in KINDS or (deadline and deadline<start):
            raise InvalidRecord()
        steps = body.get("steps",[]) if kind=="steps" else []
        if not isinstance(steps,list) or len(steps)>200 or (kind=="steps" and not steps):
            raise InvalidRecord()
        initial = number(body.get("initial",0),-1e9) if kind not in ("steps","frequency") else 0
        target = len(steps) or number(body.get("target"),-1e9)
        days = body.get("days") if kind=="frequency" else None
        if ((kind=="frequency" and (type(days)!=int or not 1<=days<=365 or target>days or target%1 or target<1))
                or (kind=="cumulative" and (target<=initial or initial<0))
                or (kind=="ascending" and target<=initial) or (kind=="descending" and target>=initial)):
            raise InvalidRecord()
        group = None
        if body.get("group"):
            name = label(body["group"])
            row = db.execute("SELECT id FROM fitquest.goal_groups WHERE profile_id=%s AND label=%s",
                             (uid,name)).fetchone()
            group = row[0] if row else db.execute("INSERT INTO fitquest.goal_groups(profile_id,label) "
                    "VALUES (%s,%s) RETURNING id",(uid,name)).fetchone()[0]
        gid = db.execute("""
            INSERT INTO fitquest.goals(profile_id,name,kind,unit,initial_value,target,frequency_period,
                starts_on,deadline,group_id) VALUES (%s,%s,%s,%s,%s,%s,make_interval(days=>%s::int),%s,%s,%s)
            RETURNING id
        """,(uid,label(body.get("name")),kind,label(body.get("unit") or "unidades"),initial,target,
             days,start,deadline,group)).fetchone()[0]
        for i,step in enumerate(steps,1):
            db.execute("INSERT INTO fitquest.goal_steps(profile_id,goal_id,position,label) VALUES (%s,%s,%s,%s)",
                       (uid,gid,i,label(step)))
        return
    gid = identifier(body.get("id"))
    args = uid,gid
    row = db.execute("SELECT kind,starts_on,state,initial_value::float,target::float FROM fitquest.goals WHERE profile_id=%s AND id=%s FOR UPDATE",
                     args).fetchone()
    if not row:
        raise InvalidRecord()
    kind,start,state,initial,old_target = row
    if action=="share" and type(body.get("shared")) is bool:
        db.execute("UPDATE fitquest.goals SET shared=%s WHERE profile_id=%s AND id=%s",(body["shared"],*args))
    elif action=="state" and body.get("state") in ("active","paused","completed","archived"):
        db.execute("UPDATE fitquest.goals SET state=%s WHERE profile_id=%s AND id=%s",(body["state"],*args))
    elif action=="edit":
        deadline = parse_day(body["deadline"]) if body.get("deadline") else None
        if deadline and deadline<start:
            raise InvalidRecord()
        target=number(body.get("target",old_target),-1e9)
        if ((kind in ("ascending","cumulative") and target<=initial)
                or (kind=="descending" and target>=initial)
                or (kind in ("steps","frequency") and target!=old_target)):
            raise InvalidRecord()
        db.execute("UPDATE fitquest.goals SET name=%s,unit=%s,deadline=%s,target=%s WHERE profile_id=%s AND id=%s",
                   (label(body.get("name")),label(body.get("unit")),deadline,target,*args))
    elif action=="link" and type(body.get("enabled")) is bool:
        instance = identifier(body.get("instance"))
        if body["enabled"]:
            if not db.execute("""SELECT 1 FROM fitquest.challenge_instances i
                     JOIN fitquest.season_participants p ON p.season_id=i.season_id
                     WHERE i.id=%s AND p.profile_id=%s AND now() BETWEEN i.starts_at AND i.ends_at""",
                     (instance,uid)).fetchone():
                raise InvalidRecord()
            db.execute("INSERT INTO fitquest.goal_challenges VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                       (*args,instance))
        else:
            db.execute("DELETE FROM fitquest.goal_challenges WHERE profile_id=%s AND goal_id=%s AND instance_id=%s",
                       (*args,instance))
    elif action=="measure" and state=="active":
        day = parse_day(body.get("day"))
        if day<start:
            raise InvalidRecord()
        log_day(db,uid,day,today)
        if kind=="steps":
            pos = body.get("position")
            if type(pos)!=int or type(body.get("done"))!=bool or not db.execute(
                "UPDATE fitquest.goal_steps SET completed_on=%s WHERE profile_id=%s AND goal_id=%s AND position=%s",
                (day if body["done"] else None,*args,pos)).rowcount:
                raise InvalidRecord()
        else:
            if kind=="frequency" and db.execute("SELECT 1 FROM fitquest.goal_entries WHERE profile_id=%s "
                    "AND goal_id=%s AND day=%s",(*args,day)).fetchone():
                return
            value = 1 if kind=="frequency" else number(body.get("value"),0 if kind=="cumulative" else -1e9)
            ref = identifier(body["entry"]) if "entry" in body else uuid4()
            values = (ref, *args, day, value, label(body["notes"]) if body.get("notes") else None)
            inserted = db.execute("""INSERT INTO fitquest.goal_entries(id,profile_id,goal_id,day,value,notes)
                VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",values)
            if not inserted.rowcount and not db.execute("""SELECT 1 FROM fitquest.goal_entries
                    WHERE id=%s AND profile_id=%s AND goal_id=%s AND day=%s AND value=%s
                    AND notes IS NOT DISTINCT FROM %s""",values).fetchone():
                raise InvalidRecord()
    else:
        raise InvalidRecord()
