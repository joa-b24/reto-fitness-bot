"""T-10 a T-12 con perfiles ficticios en el clúster local."""
from demo_auth import ORIGIN


def check(app, c, admin):
    day = "2026-01-07"
    user = "demo1"

    def request(route, data=None, expected=200, date=day):
        if data is None:
            response = c.get(f"/api/{route}?user={user}&day={date}",base_url=ORIGIN)
        else:
            response = c.post("/api/"+route,base_url=ORIGIN,headers={"Origin":ORIGIN},
                              json={"user":user,"day":date,**data})
        assert response.status_code==expected, (route, response.status_code)
        return response.json

    menu = request("nutrition")
    assert len(menu["inventory"])==27 and len(menu["recipes"])==9 and len(menu["slots"])==6
    assert sorted(tuple(r["macros"][k] for k in ("energy","protein","carbs","fat"))
                  for r in menu["recipes"])==sorted([(260,23,30,3),(294,32,29,4),(296,30,19,16),
        (373,25,64,2),(278,12,59,2),(341,16,47,11),(319,30,35,3),(243,16,27,9),(478,40,85,12)])
    recipe = next(r for r in menu["recipes"] if r["macros"]["energy"]==260)
    assignment = dict(slot=menu["slots"][0]["id"],id=recipe["id"])
    assert len(request("nutrition",dict(action="place",**assignment))["planned"])==1
    assert not request("nutrition",date="2026-01-14")["planned"]
    request("nutrition",dict(action="consume",**assignment))
    assert request("diary")["values"]["comidas"]==1
    from datetime import date
    from backend.services.reminders import agenda, reserve_due
    from check_storage import fixture_id
    meal_day = date.fromisoformat(day)
    assert not agenda(admin,fixture_id(2),meal_day,1)
    request("nutrition",dict(action="archiveFood",id=recipe["parts"][0]["id"]),400)
    recipe["parts"][0]["amount"] *= 2
    changed = request("nutrition",dict(action="recipe",**recipe))
    assert changed["eaten"][0]["snapshot"]["macros"]["energy"]==260
    assert next(r for r in changed["recipes"] if r["id"]==recipe["id"])["macros"]["energy"]!=260
    targets = dict(menu["targets"],energy=[2200,2300])
    assert request("nutrition",dict(action="targets",**targets))["targets"]==targets
    times = {s["id"]:s["time"] for s in menu["slots"]}
    times[assignment["slot"]] = "06:17"
    assert request("nutrition",dict(action="targets",times=times,**targets))["slots"][0]["time"]=="06:17"
    request("nutrition",dict(action="targets",times={**times,assignment["slot"]:"25:90"},**targets),400)
    request("nutrition",dict(action="targets",times={},**targets),400)
    # Semana independiente. Cada combinación día y horario debe sobrevivir a una nueva lectura.
    from datetime import timedelta
    monday=date(2026,4,6)
    expected=set()
    for index in range(7):
        target_day=(monday+timedelta(days=index)).isoformat()
        for slot in menu["slots"]:
            expected.add((target_day,slot["id"]))
            request("nutrition",dict(action="place",slot=slot["id"],id=recipe["id"]),date=target_day)
    full=request("nutrition",date=monday.isoformat())
    assert len(full["planned"])==42 and {(r["day"],r["slot_id"]) for r in full["planned"]}==expected
    assert not request("nutrition",date=(monday+timedelta(days=7)).isoformat())["planned"]
    replacement=next(r for r in menu["recipes"] if r["id"]!=recipe["id"])
    changed=request("nutrition",dict(action="place",slot=assignment["slot"],id=replacement["id"]),
                    date=monday.isoformat())
    assert len(changed["planned"])==42 and sum(row["recipe_id"]==replacement["id"] for row in changed["planned"])==1
    request("nutrition",dict(action="place",slot=assignment["slot"],id=None),date=monday.isoformat())
    assert len(request("nutrition",date=monday.isoformat())["planned"])==41
    food = menu["inventory"][0]
    food["amount"] = 7
    assert request("nutrition",dict(action="ingredient",**food))["inventory"][0]["amount"]==7
    request("nutrition",dict(action="consume",slot=assignment["slot"],id=None))
    assert request("diary")["values"]["comidas"]==0
    assert agenda(admin,fixture_id(2),meal_day,1)[0]["hour"]=="06:17"
    scheduled = agenda(admin,fixture_id(2),meal_day,1)[0]["scheduled"]
    with admin.transaction():
        assert len(reserve_due(admin,fixture_id(2),scheduled))==1
        assert not reserve_due(admin,fixture_id(2),scheduled)
    # El mismo guardado conserva valores manuales, objetivos privados y recetas históricas.
    date2 = "2026-01-09"
    custom_id = "custom-00000000-0000-0000-0000-000000000001"
    cfg = dict(key=custom_id,name="Demo",icon="pill",direction="+",unit="ud",category="Personal",
               style="multi",target=2,options=["Uno","Dos"])
    request("habit-settings",dict(habits=[dict(cfg,icon="invalid")]),400)
    request("habit-settings",dict(habits=[dict(cfg,target=3)]),400)
    assert request("habit-settings")["habits"]==[]
    request("habit-settings",dict(habits=[cfg]))
    assert request("habit-settings")["habits"]==[cfg]
    request("diary",dict(version=None,changes={"custom":{custom_id:["Tres"]}}),400,date2)
    slots = {menu["slots"][0]["id"]:menu["recipes"][0]["id"], menu["slots"][1]["id"]:"marked"}
    details = dict(agua=2.1,peso=1,cintura=2,slots=slots,extra={"energy":75,"protein":4,"carbs":6,"fat":3},
                   custom={custom_id:["Uno"]},body={"score":1,"obesity":"demo"},labs=[dict(name="Test",value=2,unit="u")])
    request("diary",dict(version=None,changes={**details,"agua":7}),400,date2)
    assert request("diary",date=date2)["values"]=={}
    saved = request("diary",dict(version=None,changes=details),date=date2)
    vals = saved["values"]
    current = request("nutrition",date=date2)["recipes"][0]["macros"]
    summary=next(d for d in request("profile")["days"] if d["day"]==date2)
    assert summary["vals"]["fat"]==current["fat"]+3 and summary["vals"]["carbs"]==current["carbs"]+6
    assert vals["comidas"]==2 and vals["calorias"]==current["energy"]+75
    assert vals["proteina"]==current["protein"]+4 and vals["custom"][custom_id]==["Uno"]
    assert saved["habits"]==[cfg] and saved["history"][0]["labs"]==details["labs"]
    tomorrow = request("diary",date="2026-01-10")
    assert tomorrow["previous"]=={"peso":1,"cintura":2} and tomorrow["values"]=={}
    request("diary",dict(version=None,changes=details),409,date2)
    for invalid in ({"energy":-1},{"protein":501},{"invalid":3}):
        request("diary",dict(version=saved["version"],changes={"overrides":invalid}),400,date2)
    adjusted=request("diary",dict(version=saved["version"],changes={"overrides":{"energy":100,"protein":0}}),date=date2)
    assert adjusted["values"]["calorias"]==100 and adjusted["values"]["proteina"]==0
    restored=request("diary",dict(version=adjusted["version"],changes={"overrides":{}}),date=date2)
    assert restored["values"]["calorias"]==vals["calorias"] and restored["values"]["proteina"]==vals["proteina"]
    removed=request("diary",dict(version=restored["version"],changes={"slots":dict.fromkeys(slots)}),date=date2)
    assert removed["values"]["comidas"]==0 and removed["values"]["calorias"]==75
    manual_date="2026-01-11"
    manual=request("diary",dict(version=None,changes={"calorias":80,"proteina":5}),date=manual_date)
    mark={menu["slots"][1]["id"]:"marked"}
    manual=request("diary",dict(version=manual["version"],changes={"slots":mark}),date=manual_date)
    assert manual["values"]["calorias"]==80 and manual["values"]["proteina"]==5
    assert manual["values"]["comidas"]==1
    request("diary",dict(version=manual["version"],changes={"proteina":10}),400,manual_date)
    admin.execute("""INSERT INTO fitquest.habit_targets(profile_id,habit,validity,direction,target,points)
                     VALUES (%s,'comidas','[2026-01-09,2026-01-10)','+',4,0)""",(fixture_id(2),))
    assert request("diary",date=date2)["targets"]["comidas"]==4
    assert "comidas" not in request("diary")["targets"]
    assert len(request("competition")["checkpoints"])==12
    points = admin.execute("SELECT count(*) FROM fitquest.point_events").fetchone()

    def create(kind,start,target,**extra):
        data = dict(action="create",name=kind,kind=kind,initial=start,target=target,group="Demo",
                    unit="u",start="2026-01-01",**extra)
        result = request("goals",data)
        return next(g["id"] for g in result["goals"] if g["kind"]==kind)

    for kind,start,target,value,percent in (("ascending",1200,1500,1340,46.67),
                ("descending",35,20,24.5,70),("cumulative",0,420,182,43.33)):
        gid = create(kind,start,target)
        result = request("goals",dict(action="measure",id=gid,value=value,notes="fixture"))
        assert next(g for g in result["goals"] if g["id"]==gid)["percentage"]==percent
    from uuid import uuid4
    measurement=dict(action="measure",id=gid,entry=str(uuid4()),value=3)
    for _ in range(2):
        result=request("goals",measurement)
        assert next(g for g in result["goals"] if g["id"]==gid)["current"]==185
    request("goals",dict(measurement,value=4),400)
    shared_id = gid
    request("goals",dict(action="share",id=gid,shared=True))
    edited=request("goals",dict(action="edit",id=gid,name="Lectura",unit="páginas",target=430))
    assert next(g for g in edited["goals"] if g["id"]==gid)["current"]==185
    request("goals",dict(action="state",id=gid,state="archived"))
    request("goals",dict(action="measure",id=gid,value=10),400)
    assert c.get("/api/goals?user=demo2",base_url=ORIGIN).status_code==403
    request("goals",dict(action="state",id=gid,state="active"))
    request("goals",dict(action="link",id=gid,instance=str(uuid4()),enabled=True),400)
    instance = request("retos")[0]["id"]
    for enabled in (True,False,True):
        result=request("goals",dict(action="link",id=gid,instance=instance,enabled=enabled))
        assert next(g for g in result["goals"] if g["id"]==gid)["links"]==([instance] if enabled else [])
    gid = create("steps",0,12,steps=[str(i) for i in range(12)])
    for i in range(6):
        result = request("goals",dict(action="measure",id=gid,position=i+1,done=True))
    assert next(g for g in result["goals"] if g["id"]==gid)["percentage"]==50
    year = admin.execute("SELECT extract(year FROM now() AT TIME ZONE 'America/Mexico_City')::int").fetchone()[0]
    gid = create("frequency",0,4,days=365)
    for d in (1,2,3,3):
        result = request("goals",dict(action="measure",id=gid,day=f"{year}-01-0{d}"))
    assert next(g for g in result["goals"] if g["id"]==gid)["percentage"]==75
    request("goals",dict(action="measure",id=gid,day="2999-01-01"),400)
    assert points == admin.execute("SELECT count(*) FROM fitquest.point_events").fetchone()
    request("vision",dict(tipo="meta",titulo="Demo"))
    assert request("vision")[0]["titulo"]=="Demo"
    request("vision",dict(tipo="imagen",titulo="Demo"),400)
    admin.execute("""INSERT INTO fitquest.hard75_settings VALUES
        (%s,'2026-01-01',true,'{"lecturaMin":30,"privado":1}')""",(fixture_id(2),))
    assert request("hard75")["config"]==dict(activo=True,inicio="2026-01-01",lecturaMin=30)
    from io import BytesIO
    from tempfile import TemporaryDirectory
    from PIL import Image
    with TemporaryDirectory() as photos:
        app.config["DEMO_PHOTOS"] = photos
        url = "/api/progress-photo/2026-01-07"
        def upload(body, path=url, account=user):
            return c.post(path,base_url=ORIGIN,headers={"Origin":ORIGIN,"X-FitQuest-Account":account},data=body)
        image = BytesIO()
        Image.new("RGB",(2,2)).save(image,format="PNG")
        assert upload(b"invalid").status_code==400
        assert upload(image.getvalue(),url.replace("2026","2999")).status_code==400
        assert upload(image.getvalue()).status_code==200
        from pathlib import Path
        account_folder = next(Path(photos).iterdir())
        (account_folder/"2999-01-07.jpg").write_bytes(image.getvalue())
        assert len(request("fotos"))==1
        assert upload(image.getvalue()).status_code==409
        url = request("fotos")[0]["url"]
        assert "?view=" in url and user not in url
        assert request("hard75")["days"]["2026-01-07"]["foto"] == 1
        with c.get(url,base_url=ORIGIN) as file:
            assert file.mimetype=="image/jpeg" and file.cache_control.no_store
        user = "demo2"
        request("auth/login",dict(account=user,password="fixture"))
        assert request("fotos")==[]
        assert "config" not in request("hard75")
        assert "foto" not in request("hard75")["days"].get("2026-01-07", {})
        assert c.get(url,base_url=ORIGIN).status_code==403
        assert c.get(url.split("?")[0],base_url=ORIGIN).status_code==403
        assert upload(image.getvalue()).status_code==403
    app.config.pop("DEMO_PHOTOS")
    assert request("vision")==[]
    isolated_week=c.get("/api/training?user=demo2&day=2026-12-14&week=1",base_url=ORIGIN)
    assert isolated_week.status_code==200 and not isolated_week.json["phases"] and not isolated_week.json["plans"]
    other_phase=admin.execute("SELECT id FROM fitquest.training_phases WHERE NOT archived LIMIT 1").fetchone()[0]
    request("training",dict(action="removePhase",id=str(other_phase)),409)
    isolated=request("diary",date=date2)
    assert not any(isolated[k] for k in ("values","previous","history","habits"))
    assert "comidas" not in isolated["targets"] and not request("habit-settings")["habits"]
    other = request("goals")
    assert not other["goals"] and len(other["shared"])==1 and "history" not in other["shared"][0]
    request("goals",dict(action="share",id=shared_id,shared=False),400)
    other = request("nutrition")
    assert not request("nutrition",date=monday.isoformat())["planned"]
    assert other["slots"][0]["time"]==menu["slots"][0]["time"]
    assert other["targets"]!=targets and not other["planned"] and not other["eaten"]
    request("nutrition",dict(action="place",**assignment),400)
    print("T-10 a T-12 OK: nueve recetas, consumo histórico, objetivos y privacidad")
