"""Plan original, sustituciones y ejecuciones de una participante."""
from datetime import time, timedelta
from uuid import UUID
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.repositories.dev_postgres import InvalidRecord
from .lab_values import identifier, label
from .diary import parse_day, patch_day, Conflict


# El sol se guarda por separado y no invalida una edición abierta.
WORK_VERSION = "md5(jsonb_build_array(activity,minutes,rpe,metrics->'km',notes)::text)"


def active_plan(records):
    return records.db.execute("""
        SELECT p.id FROM fitquest.training_plans p
        LEFT JOIN fitquest.active_training a ON a.profile_id=p.profile_id AND a.plan_id=p.id
        WHERE p.profile_id=%s ORDER BY a.plan_id NULLS LAST,p.id LIMIT 1
    """,
        (records.uid,)).fetchone()


def schedule(records, day, weekly=False):
    start = day-timedelta(days=day.weekday()) if weekly else day
    end = start+timedelta(days=6) if weekly else day
    with records.db.cursor(row_factory=dict_row) as cur:
        activities = cur.execute("SELECT code,name,icon FROM fitquest.activities ORDER BY name").fetchall()
        plans = cur.execute("""
            SELECT id,xmin::text AS version,activity,minutes,status,previous_id,phase_id,details,day::text,to_char(start_time,'HH24:MI') AS hour
            FROM fitquest.planned_sessions
            WHERE profile_id=%s AND day BETWEEN %s AND %s AND status<>'removed' ORDER BY day,start_time,id
        """, (records.uid,start,end)).fetchall()
        if weekly:
            phases = cur.execute("""
                SELECT id,plan_id,xmin::text AS version,title,starts_on::text AS start,ends_on::text AS "end" FROM fitquest.training_phases
                WHERE profile_id=%s AND NOT archived ORDER BY starts_on
            """, (records.uid,)).fetchall()
            if getattr(records,"timeline",False):
                selected = active_plan(records)
                phases = [f for f in phases if selected and f["plan_id"]==selected[0]]
            return dict(activities=activities,plans=plans,phases=phases,monday=start.isoformat())
        workouts = cur.execute(f"""
            SELECT id,planned_id,activity,minutes,rpe::float,outdoors,metrics,notes,{WORK_VERSION} AS version
            FROM fitquest.workout_sessions WHERE profile_id=%s AND day=%s AND NOT cancelled
            ORDER BY start_time,id
        """, (records.uid,day)).fetchall()
    return dict(activities=activities, plans=plans, workouts=workouts)


def aggregate(records, day, today):
    rows = schedule(records, day)["workouts"]
    patch_day(records, day, today, {
        "sesiones": len(rows) or None,
        "ejercicio": sum(row["minutes"] for row in rows) or None,
        "tipo_ejercicio": ",".join(dict.fromkeys(row["activity"] for row in rows)) or None,
        "sesion_exterior": int(any(row["outdoors"] for row in rows)) if rows else None,
        "rpe": max((row["rpe"] for row in rows if row["rpe"] is not None), default=None),
    }, None, derived="training")


def phase_for(records, day):
    row = records.db.execute("""
        SELECT id FROM fitquest.training_phases WHERE profile_id=%s AND NOT archived
        AND %s BETWEEN starts_on AND ends_on
    """, (records.uid,day)).fetchone()
    return row[0] if row else None


def change_phase(records, action, body):
    db, uid = records.db, records.uid
    ref = identifier(body.get("id")) if action!="createPhase" else None
    selected = active_plan(records) if getattr(records,"timeline",False) else None
    if ref and selected and not db.execute("SELECT 1 FROM fitquest.training_phases WHERE profile_id=%s AND id=%s AND plan_id=%s",
                                           (uid,ref,selected[0])).fetchone():
        raise Conflict()
    if action=="removePhase":
        if not db.execute("""
            UPDATE fitquest.training_phases SET archived=true
            WHERE profile_id=%s AND id=%s AND NOT archived
        """,(uid,ref)).rowcount:
            raise Conflict()
    else:
        name = label(body.get("title"))
        first, last = parse_day(body.get("start")), parse_day(body.get("end"))
        if last<first or db.execute("""
            SELECT 1 FROM fitquest.training_phases WHERE profile_id=%s AND NOT archived
            AND id IS DISTINCT FROM %s AND starts_on<=%s AND ends_on>=%s
        """,(uid,ref,last,first)).fetchone():
            raise InvalidRecord()
        if ref:
            if not db.execute("""
                UPDATE fitquest.training_phases SET title=%s,starts_on=%s,ends_on=%s
                WHERE profile_id=%s AND id=%s AND NOT archived
            """,(name,first,last,uid,ref)).rowcount:
                raise Conflict()
        else:
            plan = selected or db.execute("SELECT id FROM fitquest.training_plans WHERE profile_id=%s ORDER BY id LIMIT 1",
                              (uid,)).fetchone()
            if not plan:
                plan = db.execute("INSERT INTO fitquest.training_plans(profile_id,name) VALUES (%s,'Entrenamiento') RETURNING id",
                                  (uid,)).fetchone()
            db.execute("""
                INSERT INTO fitquest.training_phases(profile_id,plan_id,title,starts_on,ends_on,position)
                SELECT %s,%s,%s,%s,%s,coalesce(max(position),0)+1 FROM fitquest.training_phases
                WHERE profile_id=%s AND plan_id=%s
            """,(uid,plan[0],name,first,last,uid,plan[0]))
    # Las ejecuciones y sus referencias históricas no se reescriben.
    db.execute("""
        UPDATE fitquest.planned_sessions p SET phase_id=(
            SELECT f.id FROM fitquest.training_phases f WHERE f.profile_id=p.profile_id AND NOT f.archived
            AND p.day BETWEEN f.starts_on AND f.ends_on)
        WHERE p.profile_id=%s AND p.status IN ('planned','skipped')
    """,(uid,))


def plan_fields(body):
    try:
        hour = time.fromisoformat(body["hour"]) if body.get("hour") else None
        if hour and hour.strftime("%H:%M") != body["hour"]:
            raise InvalidRecord()
    except (TypeError,ValueError):
        raise InvalidRecord() from None
    details = {}
    for key,limit in (("title",100),("tags",160),("description",1000)):
        value = body.get(key,"")
        if not isinstance(value,str) or len(value)>limit or "\x00" in value:
            raise InvalidRecord()
        details[key] = value.strip()
    return hour,details


def change(records, day, today, body, *, duration_only=False):
    db, uid = records.db, records.uid
    action = body.get("action")
    db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"plan/{uid}",))
    # Se compara bajo el mismo bloqueo que serializa las ediciones del plan.
    if "expectedVersion" in body:
        table = {"editPhase":"training_phases", "removePhase":"training_phases",
                 "editPlan":"planned_sessions", "removePlan":"planned_sessions",
                 "reschedule":"planned_sessions", "skip":"planned_sessions",
                 "restore":"planned_sessions"}.get(action) if isinstance(action,str) else None
        if not table:
            raise InvalidRecord()
        row = db.execute(f"SELECT xmin::text FROM fitquest.{table} WHERE profile_id=%s AND id=%s",
                         (uid,identifier(body.get("id")))).fetchone()
        if not row or row[0] != body["expectedVersion"]:
            raise Conflict()
    if action in ("createPhase","editPhase","removePhase"):
        change_phase(records,action,body)
        return schedule(records,day,weekly=True)
    if action not in ("plan","reschedule","editPlan","removePlan") and day > today:
        raise InvalidRecord()
    db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{uid}/{day}",))
    ref = body.get("id")
    if ref is not None:
        try:
            ref = UUID(str(ref))
        except ValueError:
            raise InvalidRecord() from None
    activity, minutes = body.get("activity"), body.get("minutes")
    if action in ("plan","editPlan","complete","editWorkout"):
        if type(minutes) is not int or not 1 <= minutes <= 1440 or not isinstance(activity,str):
            raise InvalidRecord()
        if not db.execute("SELECT 1 FROM fitquest.activities WHERE code=%s", (activity,)).fetchone():
            raise InvalidRecord()
    plan = None
    if ref and action in ("complete","skip","reschedule","editPlan","removePlan"):
        status = body.get("expectedStatus","planned") if action=="editPlan" else "planned"
        if status not in ("planned","skipped","completed","replaced"):
            raise InvalidRecord()
        plan = db.execute("""
            SELECT activity,minutes,start_time,details FROM fitquest.planned_sessions WHERE profile_id=%s AND id=%s
            AND day=%s AND status=%s FOR UPDATE
        """, (uid,ref,day,status)).fetchone()
        if not plan:
            raise Conflict()
    if action=="removePlan" and plan:
        db.execute("UPDATE fitquest.planned_sessions SET status='removed' WHERE profile_id=%s AND id=%s",
                   (uid,ref))
    elif action=="editPlan" and plan:
        hour,details = plan_fields(body)
        if status in ("completed","replaced"):
            work=db.execute("""SELECT activity FROM fitquest.workout_sessions
                WHERE profile_id=%s AND planned_id=%s AND day=%s AND NOT cancelled""",(uid,ref,day)).fetchone()
            if not work:
                raise Conflict()
            status="completed" if activity==work[0] else "replaced"
        db.execute("""
            UPDATE fitquest.planned_sessions SET activity=%s,minutes=%s,start_time=%s,details=%s,status=%s
            WHERE profile_id=%s AND id=%s
        """,(activity,minutes,hour,Jsonb(details),status,uid,ref))
    elif action in ("plan","reschedule"):
        if action == "reschedule":
            target = parse_day(body.get("target"))
            if not plan or target == day or target < today:
                raise InvalidRecord()
            activity, minutes, hour, details = plan
            db.execute("UPDATE fitquest.planned_sessions SET status='rescheduled' WHERE profile_id=%s AND id=%s",
                       (uid,ref))
        else:
            target, ref = day, None
            hour, details = plan_fields(body)
        db.execute("""
            INSERT INTO fitquest.planned_sessions(profile_id,activity,day,minutes,previous_id,start_time,phase_id,details)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """,(uid,activity,target,minutes,ref,hour,phase_for(records,target),Jsonb(details)))
    elif action == "restore" and ref:
        if not db.execute("UPDATE fitquest.planned_sessions SET status='planned',phase_id=%s WHERE profile_id=%s "
                          "AND id=%s AND day=%s AND status='skipped'", (phase_for(records,day),uid,ref,day)).rowcount:
            raise Conflict()
    elif action == "skip" and plan:
        db.execute("UPDATE fitquest.planned_sessions SET status='skipped' WHERE profile_id=%s AND id=%s",
                   (uid,ref))
    elif action in ("complete","editWorkout"):
        effort, outside = body.get("rpe"), body.get("outdoors")
        notes, km = body.get("notes",""), body.get("km")
        if ((not duration_only and (type(effort) not in (int,float) or not 0 <= effort <= 10))
                or (action=="complete" and type(outside) is not bool)
                or not isinstance(notes,str) or len(notes)>500 or "\x00" in notes
                or (km is not None and (type(km) not in (float,int) or not 0 <= km <= 10000))):
            raise InvalidRecord()
        if action == "editWorkout":
            if not ref or not isinstance(body.get("version"),str):
                raise InvalidRecord()
            row = db.execute(f"""
                UPDATE fitquest.workout_sessions
                SET activity=%s,minutes=%s,rpe=%s,metrics=metrics || %s,notes=%s
                WHERE profile_id=%s AND day=%s AND id=%s AND NOT cancelled AND {WORK_VERSION}=%s
                RETURNING planned_id
            """, (activity,minutes,effort,Jsonb({"km":km}),notes,uid,day,ref,body["version"])).fetchone()
            if not row:
                raise Conflict()
            if row[0]:
                db.execute("""
                    UPDATE fitquest.planned_sessions
                    SET status=CASE WHEN activity=%s THEN 'completed' ELSE 'replaced' END
                    WHERE profile_id=%s AND id=%s AND day=%s
                """, (activity,uid,row[0],day))
        else:
            try:
                execution = UUID(str(body.get("execution")))
            except ValueError:
                raise InvalidRecord() from None
            db.execute("INSERT INTO fitquest.daily_logs(profile_id,day) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                       (uid,day))
            if not db.execute("""
                INSERT INTO fitquest.workout_sessions(id,profile_id,day,planned_id,activity,minutes,
                                                       rpe,outdoors,metrics,notes)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING
            """, (execution,uid,day,ref,activity,minutes,effort,outside,Jsonb({"km":km}),notes)).rowcount:
                raise Conflict()
            if plan:
                status = "completed" if plan[0]==activity else "replaced"
                db.execute("UPDATE fitquest.planned_sessions SET status=%s WHERE profile_id=%s AND id=%s",
                           (status,uid,ref))
        aggregate(records, day, today)
    elif action == "outdoors" and ref:
        outside = body.get("outdoors")
        if type(outside) is not bool:
            raise InvalidRecord()
        if not db.execute("""
            UPDATE fitquest.workout_sessions SET outdoors=%s
            WHERE profile_id=%s AND day=%s AND id=%s AND NOT cancelled
        """, (outside,uid,day,ref)).rowcount:
            raise Conflict()
        aggregate(records,day,today)
    elif action == "cancel" and ref:
        row = db.execute("""
            UPDATE fitquest.workout_sessions SET cancelled=true
            WHERE profile_id=%s AND id=%s AND day=%s AND NOT cancelled RETURNING planned_id
        """, (uid,ref,day)).fetchone()
        if not row:
            raise Conflict()
        if row[0]:
            db.execute("UPDATE fitquest.planned_sessions SET status='planned',phase_id=%s WHERE profile_id=%s AND id=%s",
                       (phase_for(records,day),uid,row[0]))
        aggregate(records, day, today)
    else:
        raise InvalidRecord()
    return schedule(records, day)
