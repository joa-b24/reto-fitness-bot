"""Puente transaccional. Una conexión por contexto de solicitud."""
import psycopg
from flask import abort, g, request

from .repositories.dev_postgres import InvalidRecord, Records


class Targets:
    def __init__(self, records, today):
        self.records, self.today = records, today

    def get_all_records(self):
        return self.records.targets(self.today)


class Ranking:
    def __init__(self, db, weekly):
        self.db, self.weekly = db, weekly

    def get_all_values(self):
        rows = self.db.execute("SELECT * FROM fitquest.dev_weekly()" if self.weekly else
                               "SELECT alias,sum(total) FROM fitquest.dev_standings() "
                               "WHERE period IS NULL GROUP BY alias ORDER BY 2 DESC,1")
        return [["Usuario","Puntos"]] + [
            ["admin" if name == "Admin Demo" else name.lower().replace(" ", ""), str(points)]
            for name,points in rows]


class Storage:
    def __init__(self, connection, extended=False, *, release=False):
        self.db = connection
        self.extended = extended
        if not self.db.autocommit or not self.db.execute("""
            SELECT current_user=%s AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolsuper AND NOT rolbypassrls
            FROM pg_roles WHERE rolname=current_user
        """, ("fq_app" if release else "fq_dev_app",)).fetchone()[0]:
            raise RuntimeError("Se requiere el rol limitado de la aplicación")

    def active(self, uid, account):
        with self.db.transaction():
            return bool(Records(self.db, uid, account).activate())

    def is_admin(self, uid):
        with self.db.transaction():
            self.db.execute("SELECT set_config('fitquest.uid', %s, true)", (str(uid),))
            return bool(self.db.execute(
                "SELECT 1 FROM fitquest.profiles WHERE id=%s AND active AND role='admin'", (uid,)
            ).fetchone())

    def sheet(self, key):
        if key in ("Leaderboard","LeaderboardTotal"):
            return Ranking(self.db, key == "Leaderboard")
        records = request.environ["fq.records"]
        return records if key == "Datos" else Targets(records, request.environ["fq.today"])

    def install(self, app):
        if self.extended:
            from backend.api.dev_features import install
            app.config["DEV_FEATURES"] = True
            install(app)

        @app.errorhandler(psycopg.Error)
        def unavailable(_):
            return {"error": "Almacenamiento no disponible"}, 503

        @app.before_request
        def begin():
            if not g.get("account"):
                return
            self.db.execute("BEGIN")
            g.db_pending = True
            records = Records(self.db, g.account_id, g.account)
            result = records.activate()
            if not result:
                abort(403)
            request.environ.update({"fq.records": records, "fq.today": result[0]})
            if request.method == "POST" and request.path == "/api/registro":
                try:
                    records.prepare(request.get_json(), result[0])
                except InvalidRecord:
                    return {"error": "Fecha o registro de ensayo inválido"}, 400

        @app.after_request
        def finish(response):
            if g.pop("db_pending", False):
                try:
                    self.db.execute("COMMIT" if response.status_code < 400 else "ROLLBACK")
                except psycopg.Error:
                    return app.make_response(({"error": "No se confirmó la transacción"}, 503))
            return response

        @app.teardown_request
        def cleanup(_):
            if g.pop("db_pending", False) and not self.db.closed:
                self.db.execute("ROLLBACK")
