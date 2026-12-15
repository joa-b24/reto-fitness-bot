"""Pruebas 4–6 sobre la base desechable de check_sql.py."""
from datetime import date
from uuid import uuid4

from demo_auth import ORIGIN, preview
from backend.dev_storage import Storage
from backend.services.competition import close_week
from check_storage import LocalAuth, fixture_id
from scripts.import_fixture import reconcile


def check(admin, db, folder):
    uid = fixture_id(2)
    auth = LocalAuth()
    app = preview(folder, auth, Storage(db, extended=True))
    app.testing = True
    c = app.test_client()
    day = "2026-01-02"

    def post(route, expected=200, **data):
        response = c.post("/api/"+route, base_url=ORIGIN, headers={"Origin":ORIGIN},
                          json={"user":"demo1", "day":day, **data})
        assert response.status_code == expected, (route, response.status_code,response.json)
        return response.json

    def get(route):
        r = c.get(f"/api/{route}?user=demo1&day={day}", base_url=ORIGIN)
        assert r.status_code == 200, (route,r.status_code)
        return r.json

    post("auth/login", account="demo1", password="fixture")
    post("auth/switch",403,account="admin",**{"from":"demo1"})
    before = get("competition")["windows"]
    assert len(before)==14 and before[0]["start"]=="2027-01-01" and before[6]["end"]=="2027-12-31"
    assert all(len(w["rows"]) == 4 for w in before)
    assert get("diary")["values"] == {}
    for key, value in (("agua",5.01),("pasos",3.5),("cintura",301),("sueño",25),("ducha",11)):
        post("diary",400,version=None,changes={key:value})
    assert get("diary")["values"] == {}
    for field in ("pasos","peso","cintura"):
        post("diary",400,version=None,changes={field:0})
    post("diary",400,version=None,changes={"pasos":49})
    admin.execute("UPDATE fitquest.habit_targets SET target=100,anti_target=75 WHERE habit='pasos'")
    r = post("diary",version=None,changes={"pasos":120,"peso":1,"cena":1,"mood":0})
    assert r["values"]["comidas"] == 1 and r["values"]["mood"] == 0
    post("diary",409,version=None,changes={"pasos":50})
    r = post("diary",version=r["version"],changes={"pasos":50,"cena":0,"peso":None})
    assert r["values"]=={"pasos":50,"mood":0,"cena":0,"comidas":0}
    assert get("competition")["windows"][7]["rows"][-1]["puntos"]==-16
    r = post("diary",version=r["version"],changes={"pasos":None})
    assert "pasos" not in r["values"]
    assert get("competition")["windows"][7]["rows"][-1]["puntos"]==-8
    post("diary",400,version=None,changes={"pasos":2},day="2999-01-01")
    post("diary",403,user="admin",version=None,changes={"pasos":2})
    post("diary",400,version=r["version"],changes={"sesiones":10})
    post("diary",400,version=r["version"],changes={"pasos":-1})

    plan = post("training",action="plan",minutes=30,activity="correr")["plans"][0]["id"]
    session = dict(action="complete",minutes=22,activity="fuerza",outdoors=True,rpe=6,km=None,
                   notes="Ensayo", execution=str(uuid4()))
    w = post("training",id=plan,**session)
    assert w["plans"][0]["status"]=="replaced"
    post("training",409,id=plan,**session)
    extra = session | {"minutes":10,"execution":str(uuid4()),"outdoors":False}
    post("training",**extra)
    post("training",409,**extra)
    assert get("diary")["values"]["ejercicio"]==32
    assert get("diary")["values"]["sesiones"]==2
    assert get("diary")["values"]["sesion_exterior"]==1
    post("training",action="outdoors",id=session["execution"],outdoors=False)
    assert get("diary")["values"]["sesion_exterior"]==0
    post("training",action="outdoors",id=session["execution"],outdoors=True)
    assert get("diary")["values"]["sesion_exterior"]==1
    edit = dict(action="editWorkout",id=session["execution"],activity="correr",minutes=36,
                km=4.5,rpe=8,notes="Cambio",version=w["workouts"][0]["version"])
    post("training",400,day="2999-01-01",**edit)
    post("training",409,day="2026-01-03",**edit)
    post("training",400,**(edit | {"minutes":0}))
    post("training",403,user="admin",**edit)
    edited = post("training",**edit)
    assert edited["plans"][0]["status"]=="completed" and len(edited["workouts"])==2
    linked = next(row for row in edited["workouts"] if row["planned_id"])
    assert linked["id"]==session["execution"] and linked["planned_id"]==plan and linked["outdoors"]
    assert linked["metrics"]["km"]==4.5 and linked["notes"]=="Cambio"
    post("training",409,**edit)
    correction=dict(action="editPlan",id=plan,minutes=21,activity="correr",title="Corrección")
    post("training",409,**correction)
    prior_version = next(p for p in edited["plans"] if p["id"]==plan)["version"]
    updated=post("training",expectedStatus="completed",expectedVersion=prior_version,**correction)
    post("training",409,expectedStatus="completed",expectedVersion=prior_version,**correction)
    assert updated["plans"][0]["minutes"]==21 and updated["workouts"]==edited["workouts"]
    free = next(row for row in edited["workouts"] if not row["planned_id"])
    saved = post("training",**(edit | {"version":free["version"],"id":free["id"],"minutes":14}))
    assert len(saved["workouts"])==2 and get("diary")["values"]["ejercicio"]==50
    assert get("diary")["values"]["sesiones"]==2
    post("training",action="cancel",id=session["execution"])
    post("training",409,**(edit | {"version":linked["version"]}))
    post("training",409,action="outdoors",id=session["execution"],outdoors=True)
    assert get("diary")["values"]["sesion_exterior"]==0
    post("training",action="skip",id=plan)
    post("training",action="cancel",id=extra["execution"])
    assert "ejercicio" not in get("diary")["values"]
    post("training",400,day="2999-01-01",**session)
    future = post("training",action="plan",minutes=45,activity="correr",day="2099-09-02",hour="09:25")
    post("training",action="reschedule",day="2099-09-02",target="2099-09-03",id=future["plans"][0]["id"])
    from backend.services.reminders import reserve_due
    from datetime import datetime, timezone
    with admin.transaction():
        assert not reserve_due(admin,uid,datetime(2099,9,2,15,25,tzinfo=timezone.utc))
        when = admin.execute("SELECT (day+start_time) AT TIME ZONE 'America/Mexico_City' "
                             "FROM fitquest.planned_sessions WHERE previous_id IS NOT NULL").fetchone()[0]
        assert not reserve_due(admin,fixture_id(1),when)
        assert len(reserve_due(admin,uid,when))==1
    with admin.transaction():
        assert not reserve_due(admin,uid,when)
    original = get("training")
    assert original["plans"][0]["status"]=="skipped"
    assert post("training",action="restore",id=plan)["plans"][0]["status"]=="planned"
    post("training",409,action="restore",id=plan)
    assert admin.execute("SELECT count(*) FROM fitquest.planned_sessions WHERE previous_id IS NOT NULL").fetchone()==(1,)

    week = c.get(f"/api/training?user=demo1&week=1&day={day}",base_url=ORIGIN).json
    assert len(week["phases"])==3 and week["monday"]=="2025-12-29"
    fields = dict(title="Fase extra",start="2026-01-01",end="2026-01-14")
    phase = post("training",action="createPhase",**fields)["phases"][0]["id"]
    assert get("training")["plans"][0]["phase_id"]==phase
    post("training",400,action="createPhase",**fields)
    post("training",409,action="removePhase",id=str(uuid4()))
    edited = post("training",action="editPhase",id=phase,**(fields | {"title":"Otra"}))
    assert edited["phases"][0]["title"]=="Otra"
    result = post("training",action="editPlan",id=plan,activity="caminar",minutes=20,title="Ruta",tags="Exterior")
    assert result["plans"][0]["details"]["title"]=="Ruta"
    post("training",action="removePhase",id=phase)
    assert get("training")["plans"][0]["phase_id"] is None
    assert not post("training",action="removePlan",id=plan)["plans"]
    post("training",409,action="removePlan",id=plan)
    post("training",409,id=plan,**session)

    # Catálogo ficticio, sin publicar premios ni reclamar contenido real.
    admin.execute("INSERT INTO fitquest.challenges(code,kind,title,points) VALUES ('b','bingo','Demo',20)")
    instance = admin.execute("""
        INSERT INTO fitquest.challenge_instances(challenge_code,season_id,starts_at,ends_at,points)
        SELECT 'b',id,now()-interval '1 day',now()+interval '1 day',20 FROM fitquest.seasons
        WHERE (now() AT TIME ZONE 'America/Mexico_City')::date BETWEEN starts_on AND ends_on RETURNING id
    """).fetchone()[0]
    admin.execute("INSERT INTO fitquest.bingo_boards VALUES (%s,'demo')",(instance,))
    admin.execute("""INSERT INTO fitquest.achievements VALUES
                  ('fixture','Demo','{"tipo":"retos","valor":1}',2)""")
    post("claim",409,instance=str(instance),code="other")
    assert post("claim",instance=str(instance),code="demo")["earned"]==["fixture"]
    post("claim",409,instance=str(instance),code="demo")
    assert admin.execute("SELECT count(*) FROM fitquest.point_events WHERE origin_type='challenge'").fetchone()==(1,)
    admin.execute("INSERT INTO fitquest.reward_catalog(kind,label) VALUES ('reward','A'),('consequence','B')")
    with admin.transaction():
        for users in ([uid,fixture_id(1)], [fixture_id(1),uid]):
            close_week(admin, date(2026,1,5),users)
        assert admin.execute("SELECT count(*) FROM fitquest.reward_assignments").fetchone()==(2,)
    for key in ("inserted","unchanged"):
        result = reconcile(admin,uid,date(2026,2,1))
        assert result[key]==5 and result["unresolved"]==["aggregate"]
    for table,where in (("point_events","origin_type='fixture'"),("progress_photos","kind='fixture'"),
                        ("habit_entries","habit='lectura'"),("user_achievements","achievement_code='fixture-import'")):
        assert admin.execute(f"SELECT count(*) FROM fitquest.{table} WHERE {where}").fetchone()==(1,)
    print("T-06 a T-09 OK: ensayo, clasificaciones, diario y sesiones")
    from check_modules import check as modules
    modules(app,c,admin)
    from backend.services.discord_link import record
    from backend.repositories.dev_postgres import InvalidRecord
    from backend.services.diary import Conflict
    from unittest import TestCase
    case = TestCase()
    from backend.services.discord_link import issue_code
    post("auth/login", account="demo1", password="fixture")
    assert get("discord")==dict(available=True,linked=False,enabled=False)
    post("discord",400,action="enable")
    old_code=issue_code(admin,7)
    code=issue_code(admin,7)
    post("discord",400,action="link",code=old_code)
    assert post("discord",action="link",code=code)==dict(available=True,linked=True,enabled=False)
    assert post("discord",action="enable")["enabled"]
    assert not post("discord",action="disable")["enabled"]
    assert not post("discord",action="unlink")["linked"]
    post("discord",400,action="link",code=code)
    expired=issue_code(admin,1)
    admin.execute("UPDATE fitquest.discord_codes SET expires_at=now()")
    post("discord",400,action="link",code=expired)
    assert post("discord",action="link",code=issue_code(admin,1))["linked"]
    post("discord",400,action="link",code=issue_code(admin,2))
    post("auth/login",account="demo2",password="fixture")
    post("discord",400,user="demo2",action="link",code=issue_code(admin,1))
    post("auth/login",account="demo1",password="fixture")
    with case.assertRaises(PermissionError):
        record(admin, db, 2, date(2026,3,1), {"pasos":100}, None)
    with case.assertRaises(InvalidRecord):
        record(admin, db, 1, date(2999,3,1), {"pasos":100}, None)
    day = "2026-03-01"
    post("auth/login", account="demo1", password="fixture")
    version = record(admin, db, 1, date.fromisoformat(day), {"pasos":100}, None)
    assert get("diary")["values"]["pasos"] == 100
    post("diary", version=version, changes={"pasos":50})
    with case.assertRaises(Conflict):
        record(admin, db, 1, date.fromisoformat(day), {"pasos":100}, version)
    assert admin.execute("SELECT points FROM fitquest.point_events WHERE profile_id=%s "
                         "AND day=%s AND origin_type='habit'", (uid,day)).fetchall()==[(-8,)]
    from backend.services.discord_link import read_record
    from datetime import timedelta
    original = get("diary")
    linked = read_record(admin, db, 1, day)
    assert linked == {key:original[key] for key in ("day","version","values")}
    next_version = record(admin, db, 1, day, {"agua":2, "calorias":450, "sueño":7, "calidad_sueño":3}, linked["version"])
    snapshot = get("diary")
    assert snapshot["version"] == next_version and snapshot["values"]["extra"]["energy"] == 450
    assert snapshot["values"]["pasos"] == 50
    post("diary",409,version=linked["version"],changes={"agua":1})
    with case.assertRaises(InvalidRecord):
        record(admin,db,1,day,{"body":{"bone":1},"agua":5.1},next_version)
    assert get("diary")==snapshot
    cleared = post("diary",version=next_version,changes={"agua":None,"sueño":None})
    linked = read_record(admin,db,1,day)
    assert linked["values"]==cleared["values"] and not {"agua","sueño","calidad_sueño"} & linked["values"].keys()
    assert record(admin,db,1,day,{"pasos":50},linked["version"])==linked["version"]
    assert admin.execute("""SELECT count(*) FROM fitquest.point_events WHERE profile_id=%s AND day=%s
        AND origin_type='habit' AND origin_key=(SELECT id::text FROM fitquest.habit_entries
        WHERE profile_id=%s AND day=%s AND habit='pasos')""",(uid,day,uid,day)).fetchone()==(1,)
    with case.assertRaises(PermissionError):
        read_record(admin, db, 2, day)
    # Con un día de diferencia respecto a la sesión, manda el huso del perfil.
    prior_zone = admin.execute("SELECT timezone FROM fitquest.profiles WHERE id=%s",(uid,)).fetchone()[0]
    db.execute("SET TIME ZONE 'Pacific/Kiritimati'")
    try:
        admin.execute("UPDATE fitquest.profiles SET timezone='Pacific/Honolulu' WHERE id=%s",(uid,))
        tomorrow = db.execute("SELECT current_date").fetchone()[0].isoformat()
        assert get("profile")["today"] == (date.fromisoformat(tomorrow)-timedelta(days=1)).isoformat()
        post("diary",400,day=tomorrow,version=None,changes={"agua":1})
        with case.assertRaises(InvalidRecord):
            record(admin,db,1,tomorrow,{"agua":1},None)
    finally:
        db.execute("RESET TIME ZONE")
        admin.execute("UPDATE fitquest.profiles SET timezone=%s WHERE id=%s",(prior_zone,uid))
    tomorrow = (date.fromisoformat(get("profile")["today"])+timedelta(days=1)).isoformat()
    for bad in (tomorrow, "2026-02-29", "20260101", "2026-03-01T00:00:00"):
        assert c.get("/api/diary?day="+bad,base_url=ORIGIN).status_code==400
        post("diary",400,day=bad,changes={"pasos":100},version=None)
        with case.assertRaises(InvalidRecord):
            read_record(admin, db, 1, bad)
        with case.assertRaises(InvalidRecord):
            record(admin, db, 1, bad, {"pasos":100}, None)
    assert not admin.execute("SELECT 1 FROM fitquest.daily_logs WHERE profile_id=%s AND day=%s",(uid,tomorrow)).fetchone()
    post("registro",403,fecha=tomorrow,entries=[{"habito":"agua","valor":2}])
    print("T-08 OK: diario compartido, fecha local, versiones, totales, aislamiento y rollback")
    print("T-14 parcial OK: vínculo único y edición entre canales simulados")
    from asyncio import run
    from backend.services.reminders import dispatch_due
    messages = []

    async def fake_dm(recipient, message):
        assert recipient == 1
        messages.append(message)
        if len(messages) == 2:
            raise TimeoutError()

    for hour in ("10:30", "11:30"):
        post("training",action="plan",day="2099-12-23",activity="fuerza",minutes=25,hour=hour)
    instants = admin.execute("SELECT (day+start_time) AT TIME ZONE 'America/Mexico_City' "
                             "FROM fitquest.planned_sessions WHERE day='2099-12-23' ORDER BY start_time").fetchall()
    assert len(instants)==2
    assert not run(dispatch_due(admin, instants[0][0], fake_dm))["delivered"]
    assert not messages
    admin.execute("""UPDATE fitquest.profiles SET notifications='{"discord":true}' WHERE id=%s""", (uid,))
    for (instant,), expected in zip(instants, ("delivered", "uncertain")):
        assert run(dispatch_due(admin, instant, fake_dm))[expected] == 1
        assert not any(run(dispatch_due(admin, instant, fake_dm)).values())
    assert len(messages)==2 and messages[0].startswith("Entrenamiento · 10:30")
    assert admin.execute("SELECT count(delivered_at) FROM fitquest.notification_deliveries "
                         "WHERE profile_id=%s", (uid,)).fetchone()==(1,)

    # Solo se alterna entre identidades verificadas de esta sesión.
    assert post("auth/login",account="admin",password="fixture")["canSwitch"]
    target = {"from":"admin","account":"demo1"}
    post("auth/switch",428,**target)
    post("auth/switch",401,password="wrong",**target)
    assert c.get("/api/auth/session",base_url=ORIGIN).json["account"]=="admin"
    assert post("auth/switch",password="fixture",**target)["account"]=="demo1"
    post("auth/switch",409,**target)
    post("discord",403,action="unlink")
    post("training",403,user="admin",action="skip",id=plan)
    get("training")
    assert post("auth/switch",**{"from":"demo1","account":"admin"})["account"]=="admin"
    assert c.get("/api/training?user=demo1&day="+day,base_url=ORIGIN).status_code==403
    assert post("auth/switch",**target)["account"]=="demo1"
    post("auth/logout")
    assert sorted(auth.closed[-2:])==["admin","demo1"]
    post("auth/login",account="admin",password="fixture")
    post("auth/switch",428,**target)

    # Presupuesto individual con un objetivo original de ocho puntos.
    post("auth/switch",password="fixture",**target)
    today=get("profile")["today"]
    custom="custom-"+str(uuid4())
    item=dict(key=custom,name="Ensayo",style="number",target=2,category="Extra",
              direction="+",unit="u",icon="star",points=92,options=[])
    old=get("habit-settings")
    assert old["rules"]["pasos"]["points"]==8
    extra=old["habits"]+[item]
    post("habit-settings",400,habits=old["habits"]+[dict(item,points=93)])
    post("habit-settings",400,habits=extra,rule=dict(key="peso",direction="+",target=2,points=0))
    post("habit-settings",habits=extra,revision=old["revision"])
    post("habit-settings",409,habits=extra,revision=old["revision"])
    def set_custom(value):
        original=c.get("/api/diary?user=demo1&day="+today,base_url=ORIGIN).json
        post("diary",day=today,version=original["version"],changes={"custom":{} if value is None else {custom:value}})
    def scores():
        return [x["points"] for x in get("profile")["events"] if x["code"]==custom]
    set_custom(3)
    assert scores()==[92]
    set_custom(1)
    assert scores()==[0]
    set_custom(2)
    post("habit-settings",habits=old["habits"]+[dict(item,points=12)])
    assert scores()==[12]
    set_custom(None)
    assert not scores()
    post("goals",400,action="create",points=1)
    post("profile",403,user="admin",settings={})
    options=dict(alias="Ensayo",avatar="star",private=True,meals=False,training=True,metrics=[],pins=[])
    assert post("profile",settings=options)["settings"]==options
    from backend.services.reminders import reminder_allowed
    assert not reminder_allowed(admin,uid,"meal")
    assert reminder_allowed(admin,uid,"sport")
    assert get("habit-settings")["rules"][custom]["points"]==12
    multi = dict(item,points=12,style="multi",options=["A","B"])
    post("habit-settings",habits=old["habits"]+[multi])
    set_custom(["A","B"])
    assert scores()==[12]
    set_custom([])
    assert not scores()
    assert custom not in read_record(admin,db,1,today)["values"]["custom"]
    post("habit-settings",habits=old["habits"]+[dict(item,points=12)])
    post("auth/switch",**{"from":"demo1","account":"admin"})
    assert not c.get("/api/profile?user=admin",base_url=ORIGIN).json["settings"]
    assert c.get("/api/profile?user=demo1",base_url=ORIGIN).status_code==403
