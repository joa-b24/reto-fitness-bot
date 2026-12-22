"""API adicional de la demo con PostgreSQL local, tras el control de sesión."""
from uuid import UUID

from flask import abort, g, request
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from backend.services import goals, nutrition, diary_details, daily_goals, profile
from backend.services.reminders import agenda

from backend.repositories.dev_postgres import InvalidRecord
from backend.services.competition import claim, reviews, standings, unlock
from backend.services.diary import Conflict, parse_day
from backend.services.training import change, schedule


def install(app):
    from . import dev_photos
    dev_photos.install(app)
    from . import preferences
    preferences.install(app)
    @app.errorhandler(InvalidRecord)
    def invalid(_):
        return {"error": "Revisa la fecha y los valores"}, 400

    @app.errorhandler(Conflict)
    def conflict(_):
        return {"error": "El registro ha cambiado. Actualiza el día antes de editarlo."}, 409

    def vision():
        rec = request.environ["fq.records"]
        if request.method == "GET":
            tiles = [r[0] for r in rec.db.execute("SELECT content FROM fitquest.vision_items "
                                                "WHERE profile_id=%s ORDER BY id",(rec.uid,))]
            for tile in tiles:
                ref = tile.pop("reference",None)
                if ref:
                    tile["url"] = f"/api/progress-photo/vision?view={g.photo_scope}&asset={ref}"
            return tiles
        data = request.get_json()
        tile = {k:data.get(k,"") for k in ("tipo","titulo","texto","autor","color")}
        if (tile["tipo"] not in ("meta","cita") or not (tile["titulo"] or tile["texto"])
                or any(not isinstance(x,str) or len(x)>1000 or "\x00" in x for x in tile.values())):
            raise InvalidRecord()
        rec.db.execute("INSERT INTO fitquest.vision_items(profile_id,kind,content) VALUES (%s,%s,%s)",
                       (rec.uid,tile["tipo"],Jsonb(tile)))
        return {"ok": True}

    app.view_functions["planning.api_vision"] = vision
    app.view_functions["planning.api_vision_post"] = vision

    def challenges():
        rec = request.environ["fq.records"]
        with rec.db.cursor(row_factory=dict_row) as cur:
            return cur.execute("""
                SELECT i.id,c.kind AS tipo,c.title AS nombre,c.description AS descripcion,i.points::float AS puntos,
                    (i.ends_at AT TIME ZONE p.timezone)::date - (now() AT TIME ZONE p.timezone)::date AS dias_restantes,
                    r.instance_id IS NOT NULL AS completado,
                    (SELECT jsonb_agg(cell.condition->>'title' ORDER BY cell.position)
                     FROM fitquest.bingo_cells cell WHERE cell.instance_id=i.id) AS cells
                FROM fitquest.challenge_instances i JOIN fitquest.challenges c ON c.code=i.challenge_code
                JOIN fitquest.profiles p ON p.id=%s
                LEFT JOIN fitquest.challenge_results r ON r.instance_id=i.id AND r.profile_id=p.id
                JOIN fitquest.seasons s ON s.id=i.season_id
                WHERE now() BETWEEN i.starts_at AND i.ends_at
                  AND (now() AT TIME ZONE p.timezone)::date BETWEEN s.starts_on AND s.ends_on
                ORDER BY i.ends_at,c.code
            """,(rec.uid,)).fetchall()

    def achievements():
        rec = request.environ["fq.records"]
        with rec.db.cursor(row_factory=dict_row) as cur:
            return cur.execute("""
                SELECT a.code AS id,a.title AS titulo,a.points::float AS puntos,
                       a.rules->>'tipo' AS tipo,a.rules->>'criterio' AS criterio,a.rules->>'valor_req' AS valor_req,
                       a.rules->>'descripcion' AS descripcion,a.rules->>'categoria' AS categoria,
                       x.earned_on::text AS fecha_completado,x.earned_on IS NOT NULL AS completado,
                       EXISTS(SELECT FROM fitquest.point_events e WHERE e.profile_id=%s
                           AND e.origin_type='achievement' AND e.origin_key=a.code) AS bonificado
                FROM fitquest.achievements a LEFT JOIN fitquest.user_achievements x
                 ON x.achievement_code=a.code AND x.profile_id=%s ORDER BY a.title
            """,(rec.uid,rec.uid)).fetchall()

    app.view_functions["challenges.api_retos"] = challenges
    app.view_functions["challenges.api_logros_usuario"] = achievements

    @app.route("/api/habit-settings", methods=["GET","POST"])
    @app.route("/api/profile", methods=["GET","POST"])
    @app.get("/api/agenda")
    @app.route("/api/goals", methods=["GET","POST"])
    @app.route("/api/nutrition", methods=["GET","POST"])
    def modules():
        records = request.environ["fq.records"]
        today = request.environ["fq.today"]
        post = request.method == "POST"
        data = request.get_json() if post else request.args
        records.timeline=bool(app.config.get("FQ_DIRECTORY"))
        if request.path == "/api/profile":
            if post:
                profile.configure(records,data)
            return profile.load(records,today)
        if request.path == "/api/habit-settings":
            if not post:
                return daily_goals.describe(records,today)
            diary_details.configure(records,data.get("habits"),today,data)
            return {"ok":True, "earned": unlock(records,today)}
        if request.path == "/api/agenda":
            return [{"kind":r["kind"], "day":r["day"], "hour":r["hour"], "label":r["label"]}
                    for r in agenda(records.db,records.uid,today)]
        if request.path == "/api/goals":
            if post:
                goals.update(records, today, data)
            return goals.list_goals(records, today)
        day = parse_day(data.get("day"))
        if post:
            nutrition.save(records, today, data)
        return nutrition.load(records, day)

    @app.route("/api/discord", methods=["GET","POST"])
    def discord_settings():
        from backend.services.discord_link import settings
        data = request.get_json() if request.method=="POST" else {"action":"status"}
        return settings(request.environ["fq.records"].db,data)

    @app.get("/api/competition")
    def competition():
        records = request.environ["fq.records"]
        checkpoints = records.db.execute("SELECT due_on::text,title FROM fitquest.checkpoints ORDER BY due_on")
        items=[dict(day=d,title=t) for d,t in checkpoints]
        result={"windows":standings(records.db),"reviews":reviews(records.db),"checkpoints":items}
        if app.config.get("FQ_DIRECTORY"):
            timeline=preferences.timeline(records)
            current=next((p for p in timeline["plans"] if p["id"]==timeline["active"]),None)
            if current:
                result["timeline"]=current
                phases=records.db.execute("""SELECT starts_on::text,title FROM fitquest.training_phases
                    WHERE profile_id=%s AND plan_id=%s AND NOT archived ORDER BY starts_on""",(records.uid,current["id"]))
                result["checkpoints"]=sorted([x for x in items if current["start"] and current["start"]<=x["day"]<=current["end"]]
                    +[dict(day=d,title=t,phase=True) for d,t in phases],key=lambda x:x["day"])
        return result

    @app.post("/api/claim")
    def complete_challenge():
        records = request.environ["fq.records"]
        data = request.get_json()
        try:
            instance = UUID(str(data["instance"]))
        except (TypeError, ValueError, KeyError):
            abort(400)
        if not claim(records.db, records.uid, instance, data.get("code"), data.get("cells")):
            raise Conflict()
        return {"earned": unlock(records, request.environ["fq.today"])}

    @app.route("/api/diary", methods=["GET","POST"])
    @app.route("/api/training", methods=["GET","POST"])
    def edit():
        records = request.environ["fq.records"]
        today = request.environ["fq.today"]
        data = request.args if request.method == "GET" else request.get_json()
        if not isinstance(data, dict):
            abort(400)
        if request.path == "/api/diary":
            return diary_details.journal(records, today, data.get("day"),
                                         None if request.method == "GET" else data,compact=request.args.get("compact")=="1")
        records.timeline=bool(app.config.get("FQ_DIRECTORY"))
        day = parse_day(data.get("day"))
        if request.method == "GET":
            return schedule(records, day, weekly=data.get("week")=="1")
        result = change(records, day, today, data)
        if data.get("action") in ("complete","editWorkout"):
            result["earned"] = unlock(records, today)
        return result
