"""T-07. Catálogo de solo lectura en un clúster descartable, sin imprimir su contenido."""
from datetime import datetime, timezone
from unittest import TestCase
import psycopg

from backend.repositories.dev_postgres import Records
from backend.services.achievements import check_logros
from backend.services.catalog import install_catalog, restore_unlocks
from backend.services.competition import publish, unlock, claim, auto_weekly, raise_target
from backend.services.diary import Conflict, patch_day
from backend.services import daily_goals
from check_storage import fixture_id


def check_live(port,password):
    from scripts.sheets_sample import source
    catalog = source(catalog=True)
    with psycopg.connect(user="fixture",password=password,port=port,host="127.0.0.1",
                          dbname="postgres",autocommit=True) as db, db.transaction(force_rollback=True):
        counts = install_catalog(db,catalog)
        assert counts == {key:len(rows) for key,rows in catalog.items()}
        assert not any(install_catalog(db,catalog).values())
        print("Catálogos conciliados", counts, flush=True)
        # Las reglas reales se contrastan únicamente con diarios de prueba.
        rec = Records(db,fixture_id(2),"demo1")
        today = rec.activate()[0]
        rows = [r for r in rec.get_all_records() if r["Hábito"].lower() not in
                {"challenge","achievement","adjustment"}]
        expected = set(check_logros(rec.account,rows,catalog["Logros"]))
        keys = {str(r["ID"]) for r in catalog["Logros"]}
        if set(unlock(rec,today)) & keys != expected:
            raise AssertionError("Diferencia entre evaluadores")
        assert not set(unlock(rec,today)) & keys
        for row in catalog["Logros"]:
            actual = db.execute("SELECT points,rules->>'tipo' FROM fitquest.achievements WHERE code=%s",
                                (row["ID"],)).fetchone()
            assert actual==(row["Puntos extra"],row["Tipo"].lower())
        print("Reglas y bonos de referencia verificados")
        exercise_rounds(db,rec,today)


def exercise_rounds(db,rec,today):
    instant = db.execute("SELECT now()").fetchone()[0]
    for kind,count in (("mini",1),("weekly",3),("bingo",1)):
        instances = publish(db,kind,instant,pick=lambda pool,n:pool[:n])
        assert len(instances)==count and instances==publish(db,kind,instant)
        assert len(set(instances))==count
    ref = instances[0]
    assert db.execute("""SELECT count(*),count(distinct condition->>'code') FROM fitquest.bingo_cells
                         WHERE instance_id=%s""",(ref,)).fetchone()==(16,16)
    key = db.execute("SELECT code FROM fitquest.bingo_boards WHERE instance_id=%s",(ref,)).fetchone()[0]
    assert not claim(db,rec.uid,ref,"incorrecto")
    assert not claim(db,rec.uid,ref,key.lower())
    for line in ([0,1,2,3],[4,5,6,7],[8,9,10,11],[12,13,14,15],[0,4,8,12],
                 [1,5,9,13],[2,6,10,14],[3,7,11,15],[0,5,10,15],[12,9,6,3]):
        with db.transaction(force_rollback=True):
            assert claim(db,rec.uid,ref,cells=line)
            assert not claim(db,rec.uid,ref,cells=[0,1,2,3])
    for bad in ([0,1,2,4],[0,1,2,2],[False,1,2,3],[0,1,2,3,4],[1,2,3],None):
        assert not claim(db,rec.uid,ref,cells=bad)
    assert claim(db,rec.uid,ref,cells=[3,2,1,0])
    assert not claim(db,rec.uid,ref,key)
    assert db.execute("""SELECT points FROM fitquest.point_events WHERE origin_type='challenge'
                      AND profile_id=%s AND origin_key=%s""",(rec.uid,str(ref))).fetchall()==[(20,)]
    expired = publish(db,"mini",datetime(2025,3,1,12,tzinfo=timezone.utc))[0]
    assert not claim(db,rec.uid,expired)
    print("Mini diario, tres semanales y bingo 4x4 sin duplicaciones")


def synthetic(db):
    with db.transaction(force_rollback=True):
        rec = Records(db,fixture_id(4),"demo3")
        today = rec.activate()[0]
        data = {
            "Logros":[dict(ID=key,Nombre="Prueba",Tipo="Valor diario",Criterio="pasos",
                           **{"Valor requerido":100,"Puntos extra":6}) for key in ("old","new")],
            "Retos":[dict(ID=f"X{i}",Nombre="Prueba",Tipo="Mini",Puntos=1) for i in range(16)] +
                    [dict(ID=code,Nombre="Prueba",Tipo="Semanal",Puntos=4) for code in ("RS01","RS02","RS03")],
            "Recompensas":[dict(ID="R1",Nombre="Prueba")],
            "Castigos":[dict(ID="C1",Nombre="Prueba")],
        }
        install_catalog(db,data)
        assert not any(install_catalog(db,data).values())
        previous = [(rec.uid,"old",today)]
        assert restore_unlocks(db,previous)==1 and restore_unlocks(db,previous)==0
        with TestCase().assertRaises(ValueError):
            restore_unlocks(db,[(rec.uid,"old",today.replace(year=today.year-1,day=1))])
        patch_day(rec,today,today,{"pasos":12350},None)
        assert {"new","demo-walk"} <= set(unlock(rec,today)) and not unlock(rec,today)
        assert db.execute("""SELECT points FROM fitquest.point_events WHERE profile_id=%s
                          AND origin_type='achievement' AND origin_key='demo-walk'""",
                          (rec.uid,)).fetchall()==[(5,)]
        assert db.execute("""SELECT origin_key,points FROM fitquest.point_events WHERE profile_id=%s
                          AND origin_type='achievement' AND origin_key IN ('old','new')""",
                          (rec.uid,)).fetchall()==[("new",6)]
        # Las metas de la prueba anterior elevan el umbral diario.
        db.execute("UPDATE fitquest.habit_targets SET target=10 WHERE profile_id=%s AND habit='pasos'", (rec.uid,))
        exercise_rounds(db,rec,today)
        assert auto_weekly(rec,today)==["RS02"] and not auto_weekly(rec,today)
        rev = daily_goals.describe(rec,today)["revision"]
        assert raise_target(rec,today,"pasos","racha",3,rev)==11
        with TestCase().assertRaises(Conflict):
            raise_target(rec,today,"pasos","racha",3,rev)
        assert db.execute("""SELECT points FROM fitquest.point_events WHERE profile_id=%s
                             AND origin_type='adjustment'""",(rec.uid,)).fetchall()==[(10,)]
        print("T-07 OK: bono nuevo único, sin retroactividad, reto automático y ajuste")
