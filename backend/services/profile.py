"""Datos del perfil activo. No devuelve datos de contacto ni vínculos de otras cuentas."""
from psycopg.rows import dict_row

from backend.repositories.dev_postgres import InvalidRecord
from . import daily_goals, nutrition
from .lab_values import label


def configure(records,body):
    settings=body.get("settings")
    if not isinstance(settings,dict) or set(settings)-{"alias","avatar","private","meals","training","pins","metrics"}:
        raise InvalidRecord()
    if settings.get("avatar") not in ("star","heart","sun","flame","trophy","moon"):
        raise InvalidRecord()
    if any(type(settings.get(k)) is not bool for k in ("private","meals","training")):
        raise InvalidRecord()
    if len(label(settings.get("alias")))>40:
        raise InvalidRecord()
    for k in ("pins","metrics"):
        vals=settings.get(k)
        if not isinstance(vals,list) or len(vals)>4 or any(label(v)!=v for v in vals) or len(set(vals))!=len(vals):
            raise InvalidRecord()
    items,meta=daily_goals.read(records,lock=True)
    meta["profile"]=settings
    daily_goals.store(records,items,meta)


def load(records,today):
    uid=records.uid
    with records.db.cursor(row_factory=dict_row) as cur:
        me=cur.execute("SELECT display_name,timezone,role FROM fitquest.profiles WHERE id=%s",(uid,)).fetchone()
        days=cur.execute("""
            WITH measures AS (
                SELECT day,habit AS code,value FROM fitquest.habit_entries WHERE profile_id=%s
                UNION ALL SELECT day,metric,to_jsonb(value) FROM fitquest.health_measurements WHERE profile_id=%s
            ), by_day AS (
                SELECT day,jsonb_object_agg(code,value) AS vals FROM measures GROUP BY day
            )
            SELECT d.day::text, d.details, coalesce(b.vals,'{}') AS vals
            FROM fitquest.daily_logs d LEFT JOIN by_day b ON b.day=d.day
            WHERE d.profile_id=%s AND d.day<=%s ORDER BY d.day
        """,(uid,uid,uid,today)).fetchall()
        snapshots = {}
        for row in cur.execute("""
            SELECT day::text, snapshot FROM fitquest.meal_entries
            WHERE profile_id=%s AND consumed AND day<=%s
        """, (uid, today)):
            snapshots.setdefault(row["day"], []).append(row["snapshot"])
        for entry in days:
            macros = nutrition.consumed_macros(snapshots.get(entry["day"], []), entry["details"])
            for key in ("carbs", "fat"):
                if macros[key] is not None:
                    entry["vals"][key] = macros[key]
        workouts=cur.execute("""
            SELECT w.day::text,a.name,w.minutes,w.metrics->'km' AS km,w.rpe::float,w.outdoors
            FROM fitquest.workout_sessions w JOIN fitquest.activities a ON a.code=w.activity
            WHERE w.profile_id=%s AND NOT w.cancelled ORDER BY w.day
        """,(uid,)).fetchall()
        plans=cur.execute("""
            SELECT day::text,status,minutes FROM fitquest.planned_sessions
            WHERE profile_id=%s AND status NOT IN ('rescheduled','removed') ORDER BY day
        """,(uid,)).fetchall()
        events=cur.execute("""
            SELECT e.day::text, e.points::float, e.origin_type AS kind,
                coalesce(h.habit,CASE WHEN e.origin_type='habit' THEN split_part(e.origin_key,':',2) END) AS code
            FROM fitquest.point_events e LEFT JOIN fitquest.habit_entries h
              ON e.profile_id=h.profile_id AND e.origin_type='habit' AND e.origin_key=h.id::text
            WHERE e.profile_id=%s ORDER BY e.day DESC,e.created_at DESC
        """,(uid,)).fetchall()
        phases=cur.execute("""
            SELECT id,plan_id,title,starts_on::text AS start,ends_on::text AS "end" FROM fitquest.training_phases
            WHERE profile_id=%s AND NOT archived ORDER BY starts_on
        """,(uid,)).fetchall()
        rewards=cur.execute("""
            SELECT a.assigned_on::text AS day,r.kind,r.label FROM fitquest.reward_assignments a
            JOIN fitquest.reward_catalog r ON r.id=a.reward_id WHERE a.profile_id=%s ORDER BY a.assigned_on DESC
        """,(uid,)).fetchall()
        challenges=cur.execute("""
            SELECT (r.completed_at AT TIME ZONE p.timezone)::date::text AS day,c.title FROM fitquest.challenge_results r
            JOIN fitquest.profiles p ON p.id=r.profile_id JOIN fitquest.challenge_instances i ON i.id=r.instance_id
            JOIN fitquest.challenges c ON c.code=i.challenge_code WHERE r.profile_id=%s ORDER BY r.completed_at DESC
        """,(uid,)).fetchall()
    if getattr(records,"timeline",False):
        from .training import active_plan
        selected=active_plan(records)
        phases=[p for p in phases if selected and p["plan_id"]==selected[0]]
    _,meta=daily_goals.read(records)
    return dict(**me,today=today.isoformat(),days=days,workouts=workouts,events=events,
                phases=phases,plans=plans,rewards=rewards,challenges=challenges,settings=meta.get("profile"))
