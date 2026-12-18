"""Ensayo en un clúster desechable. No admite URL, credenciales ni destino externo."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    if not __debug__:
        raise SystemExit("Las verificaciones requieren Python sin optimización")
    if {"--media","--private-map"}.intersection(sys.argv) and "--release-history" not in sys.argv:
        raise SystemExit("Se requiere --release-history")
    if "--preview" in sys.argv and set(sys.argv[1:]) != {"--release","--preview"}:
        raise SystemExit("La vista previa solo admite --release --preview")
    if "--release-history" in sys.argv and set(sys.argv[1:]) - {"--release-history","--private-map","--media"}:
        raise SystemExit("No combinar el ensayo privado con otra operación")
    with tempfile.TemporaryDirectory(prefix="fitquest-") as tmp:
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(("PG", "PSQL")) and k.upper() != "PAGER"}
        env.update(PGCLIENTENCODING="UTF8", PGPASSWORD=secrets.token_hex(24))
        data = Path(tmp, "db")
        log = Path(tmp, "postgres.log")

        def run(*args):
            subprocess.run(args, env=env, cwd=tmp, check=True,
                           stdin=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL if "--release-history" in sys.argv else None,
                           stdout=subprocess.DEVNULL)

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = str(s.getsockname()[1])
        password = Path(tmp, "bootstrap")
        password.write_text(env["PGPASSWORD"], encoding="ascii")
        run("initdb", "-D", data, "-U", "fixture", "-A", "scram-sha-256",
            "--pwfile=bootstrap", "--no-locale", "-E", "UTF8")
        password.unlink()
        ctl = ("pg_ctl", "-D", data, "-w")
        try:
            run(*ctl, "-l", log, "-o", f"-h 127.0.0.1 -p {port} -c log_min_error_statement=panic -c log_min_messages=panic", "start")
            client = ("psql", "-X", "-w", "-h", "127.0.0.1", "-p", port,
                      "-U", "fixture", "-d", "postgres", "-v", "ON_ERROR_STOP=1")
            sql_dir = ROOT / "tests" / "sql"
            run(*client, "-f", sql_dir / "bootstrap.sql")
            if "--release" in sys.argv or "--release-history" in sys.argv:
                sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
                from check_release import check
                check(port, env["PGPASSWORD"], "--release-history" in sys.argv, Path(tmp), run)
                return
            run(*client, "-f", ROOT / "scripts" / "supabase_preflight.sql")
            migrations = sorted((ROOT / "migrations").glob("[0-9]*.sql"))
            assert migrations
            files = [arg for path in migrations for arg in ("-f", path)]
            run(*client, "-c", "BEGIN", *files, "-c", "ROLLBACK", "-c",
                "DO $$ BEGIN IF to_regnamespace('fitquest') IS NOT NULL "
                "THEN RAISE EXCEPTION 'Rollback'; END IF; END $$")
            sys.path.insert(0, str(ROOT / "scripts"))
            from prepare_dev import build
            bundle = Path(tmp, "fitquest-dev.sql")
            bundle.write_text(build(), encoding="utf-8")
            run(*client, "-f", bundle)
            if "--capacity" in sys.argv:
                subprocess.run([*client, "-q", "-P", "pager=off", "-f", sql_dir / "capacity.sql"],
                               cwd=tmp, env=env, check=True)
            profiles = ROOT / "scripts" / "dev_profiles.sql"
            run(*client, "-1", "-f", profiles, "-f", profiles)
            # Forzar un día de diferencia entre la sesión y los perfiles de prueba.
            run(*client, "-c", "BEGIN", "-c", "SET LOCAL TIME ZONE 'Pacific/Kiritimati'",
                "-c", "UPDATE fitquest.profiles SET timezone='Pacific/Honolulu'",
                "-f", ROOT / "scripts" / "dev_privacy.sql", "-c", "ROLLBACK")
            run(*client, "-f", ROOT / "scripts" / "dev_privacy.sql")
            run(*client, "-c", "BEGIN", "-f", sql_dir / "verify.sql", "-c", "ROLLBACK")
            if "--history" in sys.argv or "--history-fixture" in sys.argv:
                from check_history import rehearse
                try:
                    rehearse(port, env["PGPASSWORD"], Path(tmp), run, live="--history" in sys.argv)
                except Exception as exc:
                    raise SystemExit("Conciliación detenida · "+type(exc).__name__) from None
            elif "--sample" in sys.argv or "--sample-habits" in sys.argv:
                import psycopg
                from check_storage import fixture_id
                from scripts.configure_dev import configure
                from sheets_sample import source, sample, import_rows, compare
                opts = dict(user="fixture", password=env["PGPASSWORD"], host="127.0.0.1",
                            port=port, autocommit=True)
                identities = {i: fixture_id(i) for i in range(1, 5)}
                try:
                    rows, issues = sample(source(), extended="--sample-habits" in sys.argv)
                    print("Sin puntos asignados", sum(r[-1] is None for r in rows))
                    print("Muestra", len(rows), issues, flush=True)
                    with psycopg.connect(dbname="postgres", **opts) as db:
                        configure(db, env["PGPASSWORD"])
                        first = min(r[1] for r in rows)
                        db.execute("UPDATE fitquest.seasons SET starts_on=least(starts_on,%s)", (first,))
                        db.execute("UPDATE fitquest.season_participants SET joined_on=least(joined_on,%s)", (first,))
                        for expected in (len(rows), 0):
                            if import_rows(db, rows, identities) != expected:
                                raise ValueError("Duplicados")
                            compare(db, rows, identities)
                            print("Conciliado. Nuevas", expected, flush=True)
                        changed = (*rows[0][:-1], (rows[0][-1] or 0) + 1)
                        try:
                            import_rows(db, [changed], identities)
                        except ValueError as exc:
                            if str(exc) != "Cambio de origen":
                                raise
                        else:
                            raise AssertionError("Cambio de origen aceptado")
                        compare(db, rows, identities)
                        print("Cambio de origen bloqueado")
                except Exception as exc:
                    raise SystemExit("Muestra detenida: " + type(exc).__name__) from None
                dump = Path(tmp, "sample.dump")
                args = ("-h","127.0.0.1","-p",port,"-U","fixture","-w")
                run("pg_dump", *args, "-Fc", "-f", dump, "postgres")
                # Una escritura ficticia posterior al respaldo, distinta de los hábitos de la muestra.
                from decimal import Decimal
                delta = [(1, rows[0][1], "foto", Decimal(1), None, None)]
                with psycopg.connect(dbname="postgres", **opts) as db:
                    if import_rows(db, delta, identities) != 1:
                        raise ValueError("Falta escritura posterior")
                    compare(db, rows+delta, identities)
                run("createdb", *args, "restore_test")
                run("pg_restore", *args, "-e", "-1", "-d", "restore_test", dump)
                with psycopg.connect(dbname="restore_test", **opts) as db:
                    compare(db, rows, identities)
                    for expected in (1, 0):
                        if import_rows(db, delta, identities) != expected:
                            raise ValueError("Reaplicación incorrecta")
                        compare(db, rows+delta, identities)
                print("Escritura posterior recuperada una sola vez")
                print("Restauración conciliada")
            elif "--storage" in sys.argv or "--catalog" in sys.argv:
                from check_storage import check
                check(port, env["PGPASSWORD"], ROOT, flow="--flow" in sys.argv, test_bot="--catalog" not in sys.argv)
                if "--catalog" in sys.argv:
                    from check_catalog import check_live
                    try:
                        check_live(port, env["PGPASSWORD"])
                    except Exception as exc:
                        raise SystemExit("Catálogo detenido · "+type(exc).__name__) from None
            print(f"PostgreSQL local OK: {len(migrations)} migraciones, rollback, integridad y permisos")
        except Exception:
            if log.exists() and not {"--release-history", "--sample", "--sample-habits", "--history", "--history-fixture", "--catalog"}.intersection(sys.argv):
                print(log.read_text(errors="replace")[-1200:])
            raise
        finally:
            if (data / "postmaster.pid").exists():
                run(*ctl, "-m", "fast", "stop")


if __name__ == "__main__":
    main()
