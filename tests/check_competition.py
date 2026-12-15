"""T-07. Se ejecuta únicamente sobre el clúster desechable de check_sql."""
from datetime import date
from unittest import TestCase

import psycopg

from backend.services.competition import award, close_week, reviews, standings
from check_storage import fixture_id


def check(admin, app_db):
    case = TestCase()
    a, b, outsider = (fixture_id(i) for i in (2, 3, 4))
    first = date(2025, 2, 28)
    second = date(2025, 3, 1)
    week = date(2025, 2, 24)
    with admin.transaction():
        sid = admin.execute("""INSERT INTO fitquest.seasons(name,starts_on,ends_on,status)
            VALUES ('Cerrada','2025-01-01','2025-12-31','active') RETURNING id""").fetchone()[0]
        admin.execute("""INSERT INTO fitquest.competition_periods(season_id,position,label,starts_on,ends_on)
            SELECT %s,k,'P'||k,make_date(2025,k*2-1,1),make_date(2025,k*2,1)+interval '1 month - 1 day'
            FROM generate_series(1,6) k""",(sid,))
        for uid in (a,b):
            admin.execute("INSERT INTO fitquest.season_participants VALUES(%s,%s,'2025-01-01')",(sid,uid))
        award(admin, a, first, "probe", "a", 9)
        award(admin, b, first, "probe", "b", 7)
        award(admin, b, second, "probe", "c", 1)
        close_week(admin, week)
    assert admin.execute("SELECT status FROM fitquest.seasons WHERE id=%s",(sid,)).fetchone()==("archived",)
    def prizes():
        return admin.execute("""SELECT profile_id,reward_id,assigned_on FROM fitquest.reward_assignments
                                 WHERE season_id=%s ORDER BY source_key""",(sid,)).fetchall()
    def changes(uid):
        with app_db.transaction():
            app_db.execute("SELECT set_config('fitquest.uid',%s,true)", (str(uid),))
            return [r for r in reviews(app_db) if r["start"].startswith("2025")]
    old = prizes()
    assert len(old)==2 and old[-1][0]==a
    baseline = changes(a)
    # Diferencias intermedias en el mismo guardado no son cambios de ganadora.
    sql = "UPDATE fitquest.point_events SET points=%s WHERE origin_type='probe' AND origin_key='b'"
    with admin.transaction():
        admin.execute(sql,(20,))
        admin.execute(sql,(7,))
    assert changes(a)==baseline
    with admin.transaction(force_rollback=True):
        admin.execute(sql,(22,))
    assert changes(a)==baseline
    with app_db.transaction():
        app_db.execute("SELECT set_config('fitquest.uid',%s,true)", (str(b),))
        assert app_db.execute(sql,(11,)).rowcount==1
        assert app_db.execute("SELECT count(*) FROM fitquest.point_events WHERE profile_id=%s",(a,)).fetchone()==(0,)
    after = changes(a)
    assert {r["kind"] for r in after if r not in baseline} == {"week","season","period"}
    assert len(after)==len(baseline)+3 and after==changes(b) and not changes(outsider)
    assert all(r["previous"]=="Demo 1" and r["current"]=="Demo 2" for r in after if r not in baseline)
    with app_db.transaction():
        app_db.execute("SELECT set_config('fitquest.uid',%s,true)", (str(a),))
        board = [w for w in standings(app_db) if w["start"].startswith("2025")]
        assert len(board)==7 and [w["rows"][0]["puntos"] for w in board[:3]]==[12,11,1]
        for row in board[0]["rows"]:
            assert row["puntos"] == sum(r["puntos"] for w in board[1:] for r in w["rows"]
                                         if r["usuario"]==row["usuario"])
    for query in ("DELETE FROM fitquest.winner_reviews", "SELECT previous_id FROM fitquest.winner_reviews",
                  "SELECT * FROM fitquest.review_leader(ARRAY[]::uuid[],current_date,current_date)"):
        with case.assertRaises(psycopg.errors.InsufficientPrivilege), app_db.transaction():
            app_db.execute(query)
    close_week(admin, week)
    assert prizes()==old
    admin.execute("DELETE FROM fitquest.point_events WHERE origin_type='probe' AND origin_key='b'")
    assert len(changes(a))==len(after)+3 and prizes()==old
    with case.assertRaises(ValueError):
        close_week(admin,date(2999,1,7),[a,b])
    print("T-07 OK: cambio semanal, bimestral y anual, historial privado, avisos netos y premios intactos")
