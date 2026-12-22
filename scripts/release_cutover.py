"""11D. Origen de ensayo local. El destino instalado requiere validación independiente."""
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
    if target.execute("""SELECT current_database() IN ('cutover_test','seeded_test') AND current_user='fixture'
              AND inet_server_addr()='127.0.0.1'::inet
              AND current_setting('fitquest.rehearsal',true)='on'""").fetchone() != (True,):
        raise ValueError("Se requiere el destino temporal de corte")
    return _transfer(source,target,simulate=simulate)


BASE = ("profiles","seasons","competition_periods","season_participants","meal_slots")


def _validate_seed(source, target):
    # El ensayo se genera restaurando la copia del destino, incluidos sus UUID.
    for name in BASE[1:]:
        compare_table(source,target,name)
    query = "SELECT id,to_jsonb(p)-'settings',settings FROM fitquest.profiles p"
    current = {uid:(profile,settings) for uid,profile,settings in target.execute(query)}
    wanted = {uid:(profile,settings) for uid,profile,settings in source.execute(query)}
    if not current or current.keys()!=wanted.keys():
        raise ValueError("Revisar identidades de destino")
    for uid,(profile,settings) in current.items():
        expected_profile,updated = wanted[uid]
        if (profile != expected_profile or "adjustments" in settings or
                settings != {k:v for k,v in updated.items() if k!="adjustments"}):
            raise ValueError("El perfil de destino ha cambiado")
        if "adjustments" in updated:
            from psycopg.types.json import Jsonb
            target.execute("UPDATE fitquest.profiles SET settings=%s WHERE id=%s",(Jsonb(updated),uid))
    compare_table(source,target,"profiles")


def _transfer(source, target, *, simulate, require_seed=False):
    local_only(source)
    with source.transaction(),target.transaction(force_rollback=simulate):
        source.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        source.execute("SET LOCAL TIME ZONE 'UTC'")
        target.execute("SET LOCAL TIME ZONE 'UTC'")
        target.execute("SET LOCAL lock_timeout='5s'")
        locks = sql.SQL(",").join(sql.Identifier("fitquest",n) for n in sorted(TABLES))
        target.execute(sql.SQL("LOCK TABLE {} IN SHARE ROW EXCLUSIVE MODE").format(locks))
        if not source.execute("SELECT 1 FROM fitquest.migration_records WHERE source='snapshot'").fetchone():
            raise ValueError("Falta conciliación")
        for key in ("activities","habits"):
            compare_table(source,target,key)
        seeded = bool(target.execute("SELECT 1 FROM fitquest.profiles LIMIT 1").fetchone())
        replay = bool(target.execute("SELECT 1 FROM fitquest.migration_records WHERE source='snapshot'").fetchone())
        if require_seed and not seeded:
            raise ValueError("Faltan perfiles de producción")
        if seeded and not replay:
            _validate_seed(source,target)
        if not replay:
            target.execute("ALTER TABLE fitquest.point_events DISABLE TRIGGER capture_closed_leaders")
        for name in TABLES:
            table = sql.Identifier("fitquest",name)
            if not replay and not (seeded and name in BASE):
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
