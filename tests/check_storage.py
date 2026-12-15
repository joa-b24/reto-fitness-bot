"""Llamado solo por check_sql con un clúster local desechable."""
from hashlib import md5
from pathlib import Path
from uuid import UUID

import psycopg

from demo_auth import ORIGIN, preview
from backend.dev_storage import Storage
from test_demo_auth import FakeAuth


def fixture_id(i):
    return UUID(md5(str(i).encode(), usedforsecurity=False).hexdigest())


class LocalAuth(FakeAuth):
    def __call__(self, path, *args, **kwargs):
        result = super().__call__(path, *args, **kwargs)
        if path == "user":
            result["id"] = str(fixture_id(UUID(result["id"]).int))
        return result


def check(port, password, folder, flow=False, test_bot=True):
    def connect(user="fixture"):
        return psycopg.connect(host="127.0.0.1", port=port, dbname="postgres",
                               user=user, password=password, autocommit=True)

    def login(c, account):
        return c.post("/api/auth/login", base_url=ORIGIN, headers={"Origin": ORIGIN},
                      json={"account": account, "password": "fixture"})

    def save(c, steps, day="2026-01-01", extra=None):
        return c.post("/api/registro", base_url=ORIGIN, headers={"Origin": ORIGIN},
                      json={"user": "demo1", "fecha": day, "entries": [
                          {"habito": "pasos", "valor": steps}, *(extra or [])]})

    def latest(c):
        return c.get("/api/latest", base_url=ORIGIN)

    with connect() as admin:
        from scripts.configure_dev import configure
        configure(admin, password)
        if flow:
            from verify_dev import verify
            verify(LocalAuth(), lambda: connect("fq_dev_app"),
                   {"demo1": "fixture", "demo2": "fixture"})
            assert admin.execute("SELECT count(*), sum(points) FROM fitquest.point_events").fetchone() == (1,-8)
            assert admin.execute("SELECT count(*) FROM fitquest.entry_revisions").fetchone() == (1,)
            return
        for attempt in range(2):
            with connect("fq_dev_app") as db:
                app = preview(Path(folder), LocalAuth(), Storage(db))
                app.testing = True
                c = app.test_client()
                assert login(c, "demo1").status_code == 200
                if not attempt:
                    assert latest(c).json == []
                    for route in ("kpi","metas","points","heatmap","plan","checkpoints","retos"):
                        r = c.get("/api/"+route+"?user=demo1", base_url=ORIGIN)
                        assert r.status_code == 200 and "X-FitQuest-Read" not in r.headers, route
                    # Fallo de la segunda fila tras escribir la primera. Debe revertir todo.
                    admin.execute("ALTER TABLE fitquest.health_measurements ADD CONSTRAINT "
                                  "fixture_check CHECK (value<>299)")
                    assert save(c, 10, extra=[{"habito": "peso", "valor": 299}]).status_code == 503
                    assert not admin.execute("SELECT * FROM fitquest.daily_logs").fetchall()
                    for _ in range(2):
                        response = save(c, 10, extra=[{"habito": "peso", "valor": 1}])
                        assert response.status_code == 200, response.status_code
                        assert response.json["results"][0]["puntos"] == 8
                    assert len(latest(c).json) == 2
                    assert save(c, 3).json["results"][0]["puntos"] == -8
                    assert save(c, 10, "2999-01-01").status_code == 400
                    assert save(c, 10, extra=[{"habito": "pasos", "valor": 5}]).status_code == 400
                    continue
                rows = latest(c).json
                assert len(rows) == 2 and {r["Hábito"]: r["Puntos"] for r in rows} == {"Pasos": -8, "Peso": ""}
                for name in ("demo2", "admin", "demo3"):
                    assert login(c, name).status_code == 200
                    assert latest(c).json == []
                    assert save(c, 10).status_code == 403
                assert login(c, "demo1").status_code == 200
                admin.execute("UPDATE fitquest.profiles SET active=false WHERE id=%s", (fixture_id(2),))
                assert latest(c).status_code == 403
                assert login(c, "demo1").status_code == 403
                with db.transaction():
                    db.execute("SELECT set_config('fitquest.uid',%s,true)", (str(fixture_id(1)),))
                    assert not db.execute("SELECT * FROM fitquest.habit_entries").fetchall()
                    try:
                        with db.transaction():
                            db.execute("UPDATE fitquest.seasons SET name='Cambio'")
                    except psycopg.errors.InsufficientPrivilege:
                        pass
                    assert db.execute("SELECT name FROM fitquest.seasons").fetchone() == ("Ensayo 3D",)
                    try:
                        with db.transaction():
                            db.execute("INSERT INTO fitquest.daily_logs VALUES (%s,'2026-01-02')",
                                       (fixture_id(3),))
                    except psycopg.errors.InsufficientPrivilege:
                        pass
                    else:
                        raise AssertionError("Escritura cruzada")
        assert admin.execute("SELECT count(*), sum(points) FROM fitquest.point_events").fetchone() == (1,-8)
        assert admin.execute("SELECT count(*) FROM fitquest.entry_revisions").fetchone() == (1,)
        print("3D OK: persistencia, edición, puntuación, perfiles y aislamiento")
        from check_features import check as features
        admin.execute("UPDATE fitquest.profiles SET active=true")
        from scripts.upgrade_dev import upgrade
        with admin.transaction():
            admin.execute(upgrade())
        try:
            with admin.transaction():
                admin.execute(upgrade())
        except psycopg.errors.RaiseException:
            pass
        else:
            raise AssertionError("Se permitió aplicar la ampliación dos veces")
        admin.execute(Path(folder,"scripts/dev_diary.sql").read_text(encoding="utf8"))
        for script in ("dev_hard75_access.sql","dev_training.sql","dev_training_sample.sql","dev_competition.sql","dev_competition_sample.sql"):
            admin.execute(Path(folder,"scripts",script).read_text(encoding="utf8"))
        admin.execute(Path(folder,"scripts/dev_competition_sample.sql").read_text(encoding="utf8"))
        assert admin.execute("""SELECT count(*) FROM fitquest.bingo_cells c
            JOIN fitquest.challenge_instances i ON i.id=c.instance_id
            WHERE i.challenge_code='demo-bingo' AND now() BETWEEN i.starts_at AND i.ends_at""").fetchone()==(16,)
        from scripts.discord_dev import install, sample
        install(admin, password)
        with admin.transaction(force_rollback=True):
            sample(admin)
            assert admin.execute("SELECT count(*) FROM fitquest.challenges WHERE code NOT LIKE 'demo-%'").fetchone()==(19,)
        with connect("fq_dev_app") as db:
            features(admin, db, Path(folder))
            from check_competition import check as check_competition
            check_competition(admin, db)
            from check_catalog import synthetic
            synthetic(admin)
            if test_bot:
                from check_discord import check as check_discord
                with connect("fq_dev_discord") as registry:
                    check_discord(admin,registry,db)
