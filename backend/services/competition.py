"""Operaciones transaccionales de competición para el adaptador PostgreSQL."""
from datetime import timedelta
from random import choice, sample
from secrets import randbelow

from psycopg.types.json import Jsonb

from backend.services.achievements import check_logros
from .weekly_rules import evaluar_reto_semanal_criterio
from .scoring import adjusted_target
from . import daily_goals


def standings(db):
    windows = {}
    for sid, name, start, end, pid, label, a, b in db.execute("""
        SELECT s.id,s.name,s.starts_on,s.ends_on,p.id,p.label,p.starts_on,p.ends_on
        FROM fitquest.seasons s LEFT JOIN fitquest.competition_periods p ON p.season_id=s.id
        ORDER BY s.starts_on DESC,p.starts_on
    """):
        for key, title, first, last in [(None, name, start, end), (pid, label, a, b)]:
            if title:
                windows.setdefault((sid, key), dict(label=title, start=first.isoformat(),
                    end=last.isoformat(), annual=key is None, rows=[]))
    for sid, pid, alias, points in db.execute("""
        SELECT * FROM fitquest.dev_standings() ORDER BY total DESC, alias
    """):
        windows[sid, pid]["rows"].append({"usuario": alias, "puntos": float(points)})
    return list(windows.values())


def reviews(db):
    """Solo transiciones confirmadas en temporadas compartidas, nunca datos del diario."""
    if not db.execute("SELECT to_regclass('fitquest.winner_reviews') IS NOT NULL").fetchone()[0]:
        return None
    return [dict(id=i, kind=kind, label=label, start=start.isoformat(), end=end.isoformat(),
                 previous=old, current=new, changed=changed.isoformat())
            for i,kind,label,start,end,old,new,changed in db.execute("""
                SELECT id,kind,label,starts_on,ends_on,previous_name,current_name,changed_at
                FROM fitquest.winner_reviews WHERE current_name IS NOT NULL ORDER BY id DESC
            """)]


def award(db, uid, day, kind, key, points):
    db.execute("INSERT INTO fitquest.daily_logs(profile_id,day) VALUES (%s,%s) ON CONFLICT DO NOTHING",
               (uid, day))
    rows = db.execute("""
        INSERT INTO fitquest.point_events(season_id,profile_id,day,origin_type,origin_key,rule_key,points)
        SELECT s.id,%s,%s,%s,%s,'catalog',%s FROM fitquest.seasons s
        JOIN fitquest.season_participants sp ON sp.season_id=s.id AND sp.profile_id=%s
        WHERE %s BETWEEN s.starts_on AND s.ends_on ON CONFLICT DO NOTHING
    """, (uid, day, kind, str(key), points, uid, day))
    if rows.rowcount != 1:
        raise ValueError("Origen o temporada ambiguos")


BINGO_LINES = (
    *(frozenset(range(i, i+4)) for i in range(0, 16, 4)),
    *(frozenset(range(i, 16, 4)) for i in range(4)),
    frozenset((0, 5, 10, 15)), frozenset((3, 6, 9, 12)),
)


def valid_line(cells):
    return (isinstance(cells, list) and len(cells) == 4
            and all(type(n) is int for n in cells) and frozenset(cells) in BINGO_LINES)


def claim(db, uid, instance, bingo_code=None, cells=None):
    # La hora y la identidad proceden de la transacción, nunca de la solicitud.
    row = db.execute("""
        SELECT c.kind,i.points,(now() AT TIME ZONE p.timezone)::date,b.code
        FROM fitquest.challenge_instances i JOIN fitquest.challenges c ON c.code=i.challenge_code
        JOIN fitquest.season_participants sp ON sp.season_id=i.season_id
        JOIN fitquest.profiles p ON p.id=sp.profile_id
        LEFT JOIN fitquest.bingo_boards b ON b.instance_id=i.id
        JOIN fitquest.seasons s ON s.id=i.season_id
        WHERE i.id=%s AND p.id=%s AND p.active AND now() BETWEEN i.starts_at AND i.ends_at
          AND (now() AT TIME ZONE p.timezone)::date BETWEEN s.starts_on AND s.ends_on
    """, (instance, uid)).fetchone()
    if not row:
        return False
    if row[0] == "bingo":
        positions = [r[0] for r in db.execute(
            "SELECT position FROM fitquest.bingo_cells WHERE instance_id=%s ORDER BY position", (instance,))]
        if positions:
            if positions != list(range(16)) or not valid_line(cells):
                return False
        elif not row[3] or not isinstance(bingo_code, str) or row[3].upper() != bingo_code.strip().upper():
            return False  # Compatibilidad con tableros antiguos sin casillas.
    if not db.execute("""
        INSERT INTO fitquest.challenge_results VALUES (%s,%s,now()) ON CONFLICT DO NOTHING
    """, (uid, instance)).rowcount:
        return False
    award(db, uid, row[2], "challenge", instance, row[1])
    return True


def unlock(records, day):
    db, uid = records.db, records.uid
    catalog = db.execute("""SELECT code,rules,points FROM fitquest.achievements a
        WHERE NOT EXISTS (SELECT FROM fitquest.user_achievements u
            WHERE u.profile_id=%s AND u.achievement_code=a.code) ORDER BY code""", (uid,)).fetchall()
    if not catalog:
        return []
    rows = records.get_all_records()
    if not rows:
        return []
    reset, first = db.execute("""
        SELECT (settings->>'achievementsFrom')::timestamptz,
               ((settings->>'achievementsFrom')::timestamptz AT TIME ZONE timezone)::date
        FROM fitquest.profiles WHERE id=%s""",(uid,)).fetchone()
    if reset:
        db.execute("SELECT set_config('fitquest.achievement_cycle','current',true)")
        changed = db.execute("SELECT 1 FROM fitquest.daily_logs WHERE profile_id=%s AND day=%s AND updated_at>=%s",
                             (uid,first,reset)).fetchone()
        rows = [r for r in rows if r["Fecha"]>first.isoformat() or (changed and r["Fecha"]==first.isoformat())]
    totals = {"puntos": db.execute("SELECT coalesce(sum(points),0) FROM fitquest.point_events "
              "WHERE profile_id=%s AND created_at>=coalesce(%s::timestamptz,'-infinity')", (uid,reset)).fetchone()[0],
              "retos": db.execute("SELECT count(*) FROM fitquest.challenge_results WHERE profile_id=%s "
                                  "AND completed_at>=coalesce(%s::timestamptz,'-infinity')",
                                  (uid,reset)).fetchone()[0],
              "habitos": sum(r["Cumplido"] == 1 for r in rows)}
    if reset and not rows and not totals["retos"] and not totals["puntos"]:
        return []
    earned = []
    habit_rows = [row for row in rows if row["Hábito"].lower() not in {"challenge","achievement","adjustment"}]
    web = set(check_logros(records.account, habit_rows, [{**rule, "id": key} for key,rule,_ in catalog]))
    for key, rule, bonus in catalog:
        kind = rule.get("tipo", "").strip().lower()
        if kind in totals:
            reached = totals[kind] >= float(rule["valor"])
        else:
            reached = key in web
        if reached and db.execute("""
            INSERT INTO fitquest.user_achievements VALUES (%s,%s,%s) ON CONFLICT DO NOTHING
        """, (uid, key, day)).rowcount:
            if bonus and not db.execute("SELECT 1 FROM fitquest.point_events WHERE profile_id=%s "
                                        "AND origin_type='achievement' AND origin_key=%s",(uid,key)).fetchone():
                award(db, uid, day, "achievement", key, bonus)
            earned.append(key)
    return earned


def close_week(db, monday, ordered_profiles=None, choose=choice):
    """Solo el proceso de cierre. Ambas asignaciones se confirman juntas."""
    with db.transaction():
        today = db.execute("SELECT (now() AT TIME ZONE 'America/Mexico_City')::date").fetchone()[0]
        if monday.weekday() != 0 or monday + timedelta(days=6) >= today:
            raise ValueError("La semana debe haber terminado")
        db.execute("SELECT pg_advisory_xact_lock(273042)")
        if ordered_profiles is None:
            ordered_profiles = [r[0] for r in db.execute("""
                SELECT p.id FROM fitquest.season_participants sp
                JOIN fitquest.seasons s ON s.id=sp.season_id
                JOIN fitquest.profiles p ON p.id=sp.profile_id AND p.active
                LEFT JOIN fitquest.point_events e ON e.profile_id=p.id AND e.season_id=sp.season_id
                    AND e.day BETWEEN %s AND %s
                WHERE s.starts_on<=%s AND s.ends_on>=%s
                GROUP BY p.id,p.display_name ORDER BY coalesce(sum(e.points),0) DESC,p.display_name,p.id
            """, (monday,monday+timedelta(days=6),monday+timedelta(days=6),monday))]
        _assign_week(db, monday, ordered_profiles, choose)
        db.execute("UPDATE fitquest.seasons SET status='archived' WHERE status='active' AND ends_on < %s",
                   (today,))


def _assign_week(db, monday, ordered_profiles, choose):
    """Solo proceso de cierre autorizado con clasificación ya ordenada. Sin tarea automática."""
    if monday.weekday() != 0 or not ordered_profiles:
        raise ValueError("Se requiere el lunes y la clasificación de referencia")
    end = monday + timedelta(days=6)
    for kind, uid in (("reward", ordered_profiles[0]), ("consequence", ordered_profiles[-1])):
        source = f"week:{monday}:{kind}"
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (source,))
        if db.execute("SELECT 1 FROM fitquest.reward_assignments WHERE source_key=%s", (source,)).fetchone():
            continue
        options = db.execute("SELECT id FROM fitquest.reward_catalog WHERE kind=%s", (kind,)).fetchall()
        if not options:
            raise ValueError("Catálogo incompleto")
        if db.execute("""
            INSERT INTO fitquest.reward_assignments(profile_id,season_id,reward_id,assigned_on,source_key)
            SELECT %s,id,%s,%s,%s FROM fitquest.seasons WHERE %s BETWEEN starts_on AND ends_on
        """, (uid, choose(options)[0], end, source, end)).rowcount != 1:
            raise ValueError("Temporada de cierre ambigua")


def publish(db, kind, starts_at, pick=sample):
    """Servicio del planificador. Un sorteo por fecha local y tipo, sin envío al canal."""
    if starts_at.utcoffset() is None or kind not in ("mini","weekly","bingo"):
        raise ValueError("Fecha o tipo inválido")
    with db.transaction():
        day = db.execute("SELECT (%s AT TIME ZONE 'America/Mexico_City')::date", (starts_at,)).fetchone()[0]
        batch = f"round:{kind}:{day}:"
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (batch,))
        existing = db.execute("""SELECT id FROM fitquest.challenge_instances
            WHERE starts_with(source_key,%s) ORDER BY source_key""", (batch,)).fetchall()
        if existing:
            return [r[0] for r in existing]
        seasons = db.execute("""SELECT id, (ends_on+1)::timestamp AT TIME ZONE 'America/Mexico_City'
            FROM fitquest.seasons WHERE %s BETWEEN starts_on AND ends_on""", (day,)).fetchall()
        if len(seasons) != 1:
            raise ValueError("Calendario ambiguo")
        season, end = seasons[0]
        expires = min(starts_at+timedelta(days=1 if kind=="mini" else 7), end-timedelta(microseconds=1))
        pool = db.execute("""SELECT code, title, description, points FROM fitquest.challenges
            WHERE kind=%s AND code NOT LIKE 'demo-%%' ORDER BY code""", ("mini" if kind=="bingo" else kind,)).fetchall()
        count = {"weekly":min(3,len(pool)), "mini":1, "bingo":16}[kind]
        if not count or count>len(pool):
            raise ValueError("Catálogo incompleto")
        selected = pick(pool,count)
        if kind=="bingo":
            db.execute("""INSERT INTO fitquest.challenges(code,kind,title,points)
                VALUES ('board-legacy','bingo','Bingo',20) ON CONFLICT DO NOTHING""")
            rows = [("board-legacy", "Bingo", None, 20)]
        else:
            rows = selected
        result = []
        for i,(code,_,_,points) in enumerate(rows):
            ref = db.execute("""INSERT INTO fitquest.challenge_instances
                (season_id,challenge_code,starts_at,ends_at,points,source_key)
                VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
                (season, code, starts_at, expires, points, batch+str(i))).fetchone()[0]
            result.append(ref)
        if kind=="bingo":
            db.execute("INSERT INTO fitquest.bingo_boards VALUES (%s,%s)", (ref, f"BNG{randbelow(9000)+1000}"))
            for pos, (code,title,description,_) in enumerate(selected):
                db.execute("INSERT INTO fitquest.bingo_cells VALUES (%s,%s,%s)",
                           (ref,pos,Jsonb(dict(code=code,title=title,description=description))))
        return result


def auto_weekly(records, today):
    """El disparador programado y el registro manual comparten la misma clave de instancia."""
    rows = records.get_all_records()
    monday = (today - timedelta(days=today.weekday())).isoformat()
    week = [r for r in rows if monday <= r["Fecha"] <= today.isoformat()]
    targets = [{**r, "Hábito":key} for key,r in daily_goals.rules(records,today).items()]
    done = []
    for ref,code in records.db.execute("""SELECT i.id,c.code FROM fitquest.challenge_instances i
          JOIN fitquest.challenges c ON c.code=i.challenge_code
          WHERE c.kind='weekly' AND now() BETWEEN i.starts_at AND i.ends_at"""):
        if evaluar_reto_semanal_criterio(code,week,targets) and claim(records.db,records.uid,ref):
            done.append(code)
    if done:
        unlock(records,today)
    return done


def raise_target(records,today,habit,kind,condition,revision):
    """El adaptador de ajustes entrega criterio y revisión de origen, nunca campos del navegador."""
    with records.db.transaction():
        rules = daily_goals.rules(records,today)
        rule = rules[habit]
        target = adjusted_target(rule["Meta"],kind,condition)
        if target is None:
            raise ValueError("Ajuste no definido")
        habits,_ = daily_goals.read(records)
        new_rule = dict(key=habit,target=target,direction=rule["Tipo"],points=rule["Puntos"])
        body = {"revision":revision}
        item = next((r for r in habits if r["key"]==habit),None)
        if item:
            item.update(new_rule)
        else:
            body["rule"] = new_rule
        daily_goals.save(records,today,habits,body)
        award(records.db,records.uid,today,"adjustment",f"{habit}:{revision}",10)
        unlock(records,today)
        return target
