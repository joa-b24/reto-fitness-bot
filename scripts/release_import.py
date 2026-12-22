"""Adaptador 11B. No acepta un destino remoto ni escribe archivos de origen."""
from dataclasses import replace
from psycopg import sql
from scripts.history_rehearsal import digest, load, prepare, local_only
from scripts.sheets_sample import read_history
from scripts.release_aux import convert
from backend.services.catalog import install_catalog

CATALOG = ("Retos", "Logros", "Recompensas", "Castigos")
AUX = ("Metas", "Visión", "Plan", "Checkpoints", "RetosHistóricos", "Rachas",
       "Leaderboard", "Estadísticas")


def selected_history(history, tabs, included, excluded_hash):
    """D-79. Seleccionar en memoria antes de importar, auditar o descargar imágenes."""
    names = {row[0] for row in history["Datos"]}
    excluded = {name for name in names if digest(name) == excluded_hash}
    if len(excluded) != 1 or names - excluded != set(included):
        raise ValueError("Se requiere revisar la cobertura de identidades")
    selected = dict(history)
    for key in ("Datos", "LogrosUsuario", "Fotos", "LeaderboardTotal"):
        selected[key] = [row for row in history[key] if row[0] not in excluded]
        if any(row[0] not in included for row in selected[key]):
            raise ValueError("Cuenta histórica inesperada")
    # Las fórmulas de rachas negativas antiguas limitaban filas físicas de Datos.
    scoped = dict(tabs)
    for key in (*AUX, *CATALOG):
        if key in tabs:
            scoped[key] = [dict(row) for row in tabs[key] if row.get("Usuario") not in excluded]
    for row in scoped.get("Rachas", []):
        if "_negative_limit" in row:
            prefix = history["Datos"][:row["_negative_limit"]]
            row["_negative_limit"] = sum(r[0] in included for r in prefix)
    # D-70. Solo quedan hitos asignados o generales sin objetivo personal.
    checkpoints = scoped.get("Checkpoints", [])
    valid = [r for r in checkpoints if r["Usuario"] in included
             or (not r["Usuario"] and r["PesoMeta"] == "")]
    if len(checkpoints) - len(valid) != 2:
        raise ValueError("Revisar las excepciones de hitos antes de importar")
    scoped["Checkpoints"] = valid
    return selected, scoped


def batch_grids(book, names, mode):
    ranges = book.values_batch_get(["'" + name + "'" for name in names],
                                   params={"valueRenderOption":mode})["valueRanges"]
    result = {}
    for name, item in zip(names, ranges, strict=True):
        if item["range"].split("!")[0].strip("'") != name:
            raise ValueError("Orden de hojas inesperado")
        rows = item.get("values", [])
        width = max(map(len, rows), default=0)
        result[name] = [row + [""] * (width-len(row)) for row in rows]
    return result


def snapshot(book):
    names = ("Datos","LogrosUsuario","Fotos","LeaderboardTotal",*CATALOG,*AUX)
    grids = batch_grids(book,names,"UNFORMATTED_VALUE")
    history = read_history(book,grids)
    tabs = {}
    for tab in (*CATALOG, *AUX):
        grid = grids[tab]
        if not grid:
            if tab in CATALOG:
                raise ValueError("Catálogo vacío")
            tabs[tab] = []
            continue
        header = [str(cell).strip() for cell in grid[0]]
        if len(set(header) - {""}) != sum(bool(key) for key in header) and tab in CATALOG:
            raise ValueError("Encabezados duplicados")
        tabs[tab] = [{k:v for k,v in zip(header, row) if k} for row in grid[1:] if any(x != "" for x in row)]
    # No almacenar fórmulas. La hoja heredada usaba rangos distintos según la fila.
    formulas = batch_grids(book,("Rachas",),"FORMULA")["Rachas"][1:]
    if len(formulas)!=len(tabs["Rachas"]):
        raise ValueError("Revisar filas de rachas")
    for row, formulas_row in zip(tabs["Rachas"],formulas):
        if "$E$2:$E$54" in formulas_row[4]:
            row["_negative_limit"] = 53
        elif "E:E" not in formulas_row[4]:
            raise ValueError("Fórmula negativa no reconocida")
    if history["Logros"] != [[row["ID"], row["Nombre"]] for row in tabs["Logros"]]:
        raise ValueError("El catálogo cambió durante la lectura")
    return history, tabs


def auxiliary_fingerprint(db):
    # También detectar ediciones o pérdidas de filas que no cambian el recuento.
    result = {}
    for table in ("profiles", "legacy_archive", "achievements", "challenges", "reward_catalog", "habit_targets",
                  "vision_items", "checkpoints", "training_plans", "training_phases",
                  "planned_sessions", "challenge_instances", "meal_slots"):
        rows = db.execute(sql.SQL("SELECT to_jsonb(t)::text FROM fitquest.{} t ORDER BY 1")
                          .format(sql.Identifier(table)))
        result[table] = digest(rows.fetchall())
    return digest(result)


def migrate(db, history, tabs, accounts):
    local_only(db)
    facts, issues = prepare(history, accounts, latest=True)
    if any(issues[k] for k in ("cuenta_sin_mapa", "pendientes", "logro_sin_referencia_unica",
                               "sin_correspondencia", "invalidas")):
        raise ValueError("Correspondencias pendientes")
    if (len(facts) + issues["revisiones"] + issues["medicion_apartada"] !=
            sum(len(history[tab]) for tab in ("Datos", "LogrosUsuario", "Fotos"))):
        raise ValueError("Cobertura incompleta")
    codes = {digest(str(r["ID"]).strip()): str(r["ID"]).strip() for r in tabs["Logros"]}
    facts = [replace(f, code=codes[f.code]) if f.kind == "achievement" else f for f in facts]
    with db.transaction():
        fingerprint = digest([history, tabs, sorted(accounts.items())])
        old = db.execute("SELECT fingerprint FROM fitquest.migration_records WHERE source='snapshot'").fetchall()
        if old and old != [(fingerprint,)]:
            raise ValueError("Cambio de origen o mapa")
        if not old:
            db.execute("INSERT INTO fitquest.migration_records VALUES "
                       "('snapshot','11B','snapshot','11B',%s,now())", (fingerprint,))
        if old:
            actual = auxiliary_fingerprint(db)
            if db.execute("SELECT fingerprint FROM fitquest.migration_records WHERE source='auxiliary'").fetchall() != [(actual,)]:
                raise ValueError("Diferencias auxiliares de destino")
        counts = install_catalog(db, tabs)
        if not old:
            auxiliary = convert(db, tabs, accounts)
            db.execute("INSERT INTO fitquest.migration_records VALUES "
                       "('auxiliary','11B','auxiliary','11B',%s,now())",(auxiliary_fingerprint(db),))
            print("Conversión auxiliar", auxiliary)
        if not old:
            if db.execute("SELECT 1 FROM fitquest.point_events LIMIT 1").fetchone():
                raise ValueError("El destino ya tiene puntos")
            db.execute("ALTER TABLE fitquest.point_events DISABLE TRIGGER capture_closed_leaders")
        created = load(db, facts, release=True)
        if not old:
            db.execute("ALTER TABLE fitquest.point_events ENABLE TRIGGER capture_closed_leaders")
    return facts, issues, counts, created
