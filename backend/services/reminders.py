"""Agenda, reserva y entrega por un transporte privado inyectado. Sin tareas activas."""
from datetime import date, timedelta
from psycopg.pq import TransactionStatus
from psycopg.rows import dict_row
from .nutrition import SLOT_TIME


def agenda(db, uid, day, days=7):
    with db.cursor(row_factory=dict_row) as cur:
        return cur.execute(f"""
            WITH entries AS (
                SELECT p.profile_id,p.day,p.start_time AS hour,'sport' AS kind,
                       coalesce(nullif(p.details->>'title',''),a.name) AS label,'sport:'||p.id::text AS event_key
                FROM fitquest.planned_sessions p JOIN fitquest.activities a ON a.code=p.activity
                WHERE p.status='planned'
                UNION ALL
                SELECT m.profile_id,m.day,{SLOT_TIME},'meal',r.name,'meal:'||m.id::text
                FROM fitquest.planned_meals m
                JOIN fitquest.meal_slots s ON s.profile_id=m.profile_id AND s.id=m.slot_id
                JOIN fitquest.recipes r ON r.profile_id=m.profile_id AND r.id=m.recipe_id
                LEFT JOIN fitquest.diary_preferences prefs ON prefs.profile_id=m.profile_id
                WHERE NOT m.cancelled AND NOT r.archived AND NOT EXISTS (
                    SELECT FROM fitquest.meal_entries e WHERE e.profile_id=m.profile_id
                    AND e.day=m.day AND e.slot_id=m.slot_id AND e.consumed)
            )
            SELECT e.event_key,e.kind,e.label,e.day::text,to_char(e.hour,'HH24:MI') AS hour,
                   (e.day+e.hour) AT TIME ZONE p.timezone AS scheduled
            FROM entries e JOIN fitquest.profiles p ON p.id=e.profile_id AND p.active
            WHERE p.id=%s AND e.day>=%s AND e.day<%s ORDER BY e.day,e.hour,e.event_key
        """, (uid,day,day+timedelta(days=days))).fetchall()


def reminder_allowed(db,uid,kind):
    row=db.execute("""SELECT habits->-1->'_settings'->'profile' FROM fitquest.diary_preferences
                      WHERE profile_id=%s""",(uid,)).fetchone()
    prefs=(row and row[0]) or {}
    return prefs.get("meals" if kind=="meal" else "training", True)


def reserve_due(db, uid, instant):
    """Solo pruebas. La persona que llama controla la transacción y simula la entrega."""
    if instant.tzinfo is None:
        raise ValueError("Se necesita zona horaria")
    row = db.execute("SELECT (%s AT TIME ZONE timezone)::date FROM fitquest.profiles "
                     "WHERE id=%s AND active",(instant,uid)).fetchone()
    if not row:
        return []
    reserved = []
    for item in agenda(db,uid,row[0],1):
        scheduled = item["scheduled"]
        if (scheduled and scheduled <= instant < scheduled+timedelta(minutes=1)
                and reminder_allowed(db,uid,item["kind"])):
            if db.execute("""
                INSERT INTO fitquest.notification_deliveries(profile_id,event_key,scheduled_at)
                VALUES (%s,%s,%s) ON CONFLICT DO NOTHING
            """,(uid,item["event_key"],scheduled)).rowcount:
                reserved.append(item)
    return reserved


async def dispatch_due(db, instant, send_private):
    """Una reserva por evento. Una entrega incierta se conserva para revisión manual."""
    if not db.autocommit or db.info.transaction_status != TransactionStatus.IDLE or instant.utcoffset() is None:
        raise ValueError("Se requiere conexión libre y hora con zona")
    report = {"delivered": 0, "uncertain": 0, "skipped": 0}
    profiles = db.execute("""
        SELECT p.id,c.discord_id FROM fitquest.profiles p JOIN fitquest.discord_connections c ON c.profile_id=p.id
        WHERE p.active AND p.notifications->'discord'='true'::jsonb
    """).fetchall()
    for uid, recipient in profiles:
        with db.transaction():
            due = reserve_due(db, uid, instant)
        for item in due:
            destination = db.execute("""
                SELECT c.discord_id FROM fitquest.profiles p JOIN fitquest.discord_connections c
                ON c.profile_id=p.id WHERE p.id=%s AND p.active
                AND p.notifications->'discord'='true'::jsonb
            """, (uid,)).fetchone()
            if (destination != (recipient,) or not reminder_allowed(db,uid,item["kind"])
                    or item not in agenda(db, uid, date.fromisoformat(item["day"]), 1)):
                report["skipped"] += 1
                continue
            title = "Comida" if item["kind"] == "meal" else "Entrenamiento"
            try:
                await send_private(int(recipient), f"{title} · {item['hour']} · {item['label']}")
            except (TimeoutError, ConnectionError):
                report["uncertain"] += 1
                continue
            db.execute("UPDATE fitquest.notification_deliveries SET delivered_at=now() "
                       "WHERE profile_id=%s AND event_key=%s AND delivered_at IS NULL",
                       (uid, item["event_key"]))
            report["delivered"] += 1
    return report
