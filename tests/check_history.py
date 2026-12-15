"""Ensayo T-06 en dos bases nuevas de un clúster local sin salidas de datos individuales."""
from collections import Counter, defaultdict
from dataclasses import replace
from decimal import Decimal
import psycopg

from check_storage import fixture_id
from scripts.configure_dev import configure
from scripts.history_rehearsal import compare, load, prepare, number
from scripts.sheets_sample import source


def fixture():
    return {
        "Datos": [
            ["a", "2026-01-01", "Lectura", 1, 0, -1],
            ["a", "2026-01-01", "Lectura", 10, 1, 2],
            ["a", "2026-01-02", "Pasos", 200, 0, -2],
            ["b", "2026-01-02", "Agua", 1, "", ""],
            ["a", "2026-01-01", "Tipo_ejercicio", "prueba", "", ""],
            ["a", "2026-01-01", "Peso", 1, "", ""],
            ["b", "2026-01-02", "Logro: prueba", 1, 1, 7],
        ],
        "Fotos": [["a", "2026-01-01", 1, "https://example.invalid/fixture", "", "progreso"]],
        "Logros": [["L1", "Prueba"]],
        "LogrosUsuario": [["b", "L1", "2026-01-02"]],
        "LeaderboardTotal": [["a", -1], ["b", 7]],
    }


def check_totals(db, tables, accounts, facts):
    source_totals = defaultdict(Decimal)
    for who, _, _, _, _, score in tables["Datos"]:
        source_totals[accounts[who]] += number(score) if score != "" else 0
    ranking = {accounts[row[0]]: number(row[1]) for row in tables["LeaderboardTotal"]}
    if len(ranking) != len(tables["LeaderboardTotal"]) or source_totals != ranking:
        raise ValueError("El ranking y el diario de origen no coinciden")
    actual = dict(db.execute("""SELECT d.profile_id,coalesce(sum(e.points),0)
          FROM fitquest.daily_logs d LEFT JOIN fitquest.point_events e
          ON e.profile_id=d.profile_id AND e.day=d.day GROUP BY d.profile_id"""))
    matches = sum(actual.get(key) == value for key,value in ranking.items())
    order_changed = any((actual.get(a,0) > actual.get(b,0)) != (ranking[a] > ranking[b])
                        for a in ranking for b in ranking)
    for f in facts:
        ranking[f.owner] -= sum(points or 0 for _, _, points in f.previous)
    print("Coincidencias con 1.0", matches, "de", len(ranking), "· cambio de orden", order_changed,
          "· diferencias sin justificar", sum(actual.get(key) != value for key,value in ranking.items()))
    return actual == ranking


def rehearse(port, password, tmp, run, live):
    tables = source(history=True) if live else fixture()
    names = sorted({r[0] for tab in ("Datos", "Fotos", "LogrosUsuario") for r in tables[tab] if r and r[0]})
    if not 0 < len(names) <= 4:
        raise ValueError("Falta mapa de ensayo")
    accounts = {name: fixture_id(i) for i,name in enumerate(names,1)}
    facts, issues = prepare(tables, accounts, latest=True)
    print("Fuente", {key:len(rows) for key, rows in tables.items()}, flush=True)
    print("Destinos", dict(Counter(f.kind for f in facts)), "Revisión", dict(issues), flush=True)
    if not facts:
        raise ValueError("Sin datos conciliables")
    args = ("-h","127.0.0.1","-p",port,"-U","fixture","-w")
    opts = dict(user="fixture", password=password, host="127.0.0.1", port=port, autocommit=True)
    print("Movimientos vigentes", sum(f.points is not None for f in facts))
    print("Carga y comprobación de segunda pasada", flush=True)
    with psycopg.connect(dbname="postgres", **opts) as db:
        configure(db, password)
        db.execute("SET fitquest.rehearsal='on'")
        first, last = min(f.day for f in facts), max(f.day for f in facts)
        db.execute("UPDATE fitquest.seasons SET starts_on=least(starts_on,%s),ends_on=greatest(ends_on,%s)",
                   (first,last))
        db.execute("UPDATE fitquest.season_participants SET joined_on=least(joined_on,%s)", (first,))
        for expected in (len(facts), 0):
            count = load(db, facts)
            if count != expected:
                raise ValueError("Repetición inconsistente")
            print("Altas", count, flush=True)
        for changed in (facts[:-1], [replace(facts[0], value="changed"), *facts[1:]]):
            try:
                load(db, changed)
            except ValueError:
                pass
            else:
                raise AssertionError("Falta detectar cambio de datos")
        compare(db, facts)
        # Detectar daños en destino aunque las huellas de la importación sigan intactas.
        with db.transaction(force_rollback=True):
            db.execute("UPDATE fitquest.point_events SET points=points+1 WHERE rule_key='history'")
            try:
                load(db, facts)
            except ValueError as exc:
                if str(exc) != "Diferencias de destino":
                    raise
            else:
                raise AssertionError("No se detectó el cambio de destino")
        compare(db, facts)
        matched = check_totals(db, tables, accounts, facts)
    dump = tmp / "rehearsal.dump"
    run("pg_dump", *args, "-Fc", "-f", dump, "postgres")
    run("createdb", *args, "restore_test")
    run("pg_restore", *args, "-e", "-1", "-d", "restore_test", dump)
    with psycopg.connect(dbname="restore_test", **opts) as db:
        db.execute("SET fitquest.rehearsal='on'")
        if load(db, facts) or check_totals(db, tables, accounts, facts) != matched:
            raise ValueError("Diferencia tras restaurar")
    explained = {"grupos_identicos", "grupos_divergentes", "divergentes_con_puntos_distintos",
                 "revisiones", "filas_repetidas", "medicion_apartada"}
    if not matched or set(issues) - explained or issues["medicion_apartada"] > int(live):
        raise AssertionError("Diferencias pendientes")
    if len(facts) + issues["revisiones"] + issues["medicion_apartada"] != sum(
            len(tables[k]) for k in ("Datos","Fotos","LogrosUsuario")):
        raise AssertionError("Cobertura incompleta")
    print("Restauración verificada · sin diferencias inexplicadas")
