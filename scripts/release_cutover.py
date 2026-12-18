"""11D. Transferencia transaccional de un ensayo verificado a otro destino local."""
from psycopg import sql
from scripts.history_rehearsal import local_only

TABLES = """profiles legacy_archive seasons competition_periods season_participants checkpoints meal_slots
habit_targets daily_logs habit_entries health_measurements progress_photos vision_items
training_plans training_phases planned_sessions challenges challenge_instances achievements
user_achievements reward_catalog entry_revisions point_events migration_records""".split()


def compare_table(source, target, name):
    query = sql.SQL("SELECT to_jsonb(t)::text FROM fitquest.{} t").format(sql.Identifier(name))
    if sorted(source.execute(query).fetchall()) != sorted(target.execute(query).fetchall()):
        raise ValueError("Contenido de destino distinto")


def transfer(source, target, *, simulate):
    local_only(source)
    if target.execute("""SELECT current_database()='cutover_test' AND current_user='fixture'
              AND inet_server_addr()='127.0.0.1'::inet
              AND current_setting('fitquest.rehearsal',true)='on'""").fetchone() != (True,):
        raise ValueError("Se requiere el destino temporal de corte")
    with source.transaction(),target.transaction(force_rollback=simulate):
        source.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        source.execute("SET LOCAL TIME ZONE 'UTC'")
        target.execute("SET LOCAL TIME ZONE 'UTC'")
        target.execute("LOCK TABLE fitquest.profiles IN ACCESS EXCLUSIVE MODE")
        if not source.execute("SELECT 1 FROM fitquest.migration_records WHERE source='snapshot'").fetchone():
            raise ValueError("Falta conciliación")
        for key in ("activities","habits"):
            compare_table(source,target,key)
        replay = bool(target.execute("SELECT 1 FROM fitquest.profiles LIMIT 1").fetchone())
        if not replay:
            target.execute("ALTER TABLE fitquest.point_events DISABLE TRIGGER capture_closed_leaders")
        for name in TABLES:
            table = sql.Identifier("fitquest",name)
            if not replay:
                if target.execute(sql.SQL("SELECT 1 FROM {} LIMIT 1").format(table)).fetchone():
                    raise ValueError("Destino parcialmente ocupado")
                with source.cursor().copy(sql.SQL("COPY {} TO STDOUT").format(table)) as reader:
                    with target.cursor().copy(sql.SQL("COPY {} FROM STDIN").format(table)) as writer:
                        for chunk in reader:
                            writer.write(chunk)
            compare_table(source,target,name)
        if not replay:
            target.execute("ALTER TABLE fitquest.point_events ENABLE TRIGGER capture_closed_leaders")
        target.execute("SET CONSTRAINTS ALL IMMEDIATE")
        if target.execute("SELECT 1 FROM fitquest.winner_reviews LIMIT 1").fetchone():
            raise ValueError("Aviso de cambio de ganadora inesperado")
        return not replay
