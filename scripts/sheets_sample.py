"""Lectura acotada. Solo emite conteos, nunca filas ni excepciones de Google."""
from pathlib import Path
import json
import os
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256


EXTRA = frozenset(("pasos","ejercicio","rpe","sesiones","sesion_exterior","sin_azucar",
                   "agua","calorias","proteina","comidas","alimentacion","celular",
                   "dientes","ducha","sueño","calidad_sueño","siesta","mood"))


def sample(rows, extended=False):
    """No exportar identificadores de Sheets. Separar todas las claves ambiguas."""
    people, groups, issues = {}, defaultdict(list), Counter()
    allowed = {"lectura","duolingo"}
    if extended:
        allowed.update(EXTRA)
    for row in rows:
        if len(row) < 3 or str(row[2]).strip().lower() not in allowed:
            issues["fuera"] += 1
            continue
        try:
            who, day, code, value, met, points = [*row, *([""] * (6-len(row)))]
            if not isinstance(who, str) or not who.strip():
                raise ValueError()
            day = date.fromisoformat(day)
            number = Decimal(str(value))
            if extended and met == "" and points == "":
                passed, score = None, None
            elif met in (0, 1, "0", "1"):
                passed, score = bool(int(met)), Decimal(str(points))
            else:
                raise ValueError()
            if not number.is_finite() or (score is not None and not score.is_finite()):
                raise ValueError()
        except (TypeError, ValueError, InvalidOperation):
            issues["invalidas"] += 1
            continue
        alias = people.setdefault(who, len(people)+1)
        groups[alias, day, code.strip().lower()].append((number, passed, score))
    clean = [(*key,*items[0]) for key,items in groups.items() if len(items)==1]
    ambiguous = [items for items in groups.values() if len(items)>1]
    issues["ambiguas"] = sum(map(len,ambiguous))
    issues["grupos_identicos"] = sum(len(set(items))==1 for items in ambiguous)
    issues["grupos_divergentes"] = len(ambiguous) - issues["grupos_identicos"]
    if len(people) > 4 or not clean:
        raise ValueError("Muestra incompatible")
    return clean, dict(issues)


def import_rows(db, rows, identities):
    """Solo clúster efímero. Fechas y puntos originales, sin recalcular reglas."""
    if not db.execute("SELECT current_user='fixture' AND inet_server_addr()='127.0.0.1'::inet "
                      "AND current_database() IN ('postgres','restore_test')").fetchone()[0]:
        raise ValueError("Destino no permitido")
    inserted = 0
    with db.transaction():
        for n, day, code, value, met, points in rows:
            uid = identities[n]
            key = f"{uid}/{day}/{code}"
            digest = sha256(str((value, met, points)).encode()).hexdigest()
            new = db.execute("""
                INSERT INTO fitquest.migration_records VALUES
                ('sample',%s,'habit',%s,%s,now()) ON CONFLICT DO NOTHING
            """, (key, key, digest)).rowcount
            if not new:
                if db.execute("SELECT fingerprint FROM fitquest.migration_records "
                              "WHERE source='sample' AND source_key=%s AND destination='habit'",
                              (key,)).fetchone() != (digest,):
                    raise ValueError("Cambio de origen")
                continue
            season = db.execute("SELECT id FROM fitquest.seasons WHERE %s BETWEEN starts_on "
                                "AND ends_on", (day,)).fetchall()
            if len(season) != 1:
                raise ValueError("Periodo sin correspondencia")
            db.execute("INSERT INTO fitquest.daily_logs(profile_id,day) VALUES (%s,%s) "
                       "ON CONFLICT DO NOTHING", (uid, day))
            entry = db.execute("INSERT INTO fitquest.habit_entries(profile_id,day,habit,value,met) "
                               "VALUES (%s,%s,%s,to_jsonb(%s::numeric),%s) RETURNING id",
                               (uid, day, code, value, met)).fetchone()[0]
            if points is not None:
                db.execute("INSERT INTO fitquest.point_events(season_id,profile_id,day,origin_type,"
                           "origin_key,rule_key,points) VALUES (%s,%s,%s,'habit',%s,'demo',%s)",
                           (season[0][0], uid, day, str(entry), points))
            inserted += 1
    return inserted


def compare(db, rows, identities):
    actual = db.execute("""
        SELECT h.profile_id,h.day,h.habit,h.value::numeric,h.met,p.points
        FROM fitquest.habit_entries h LEFT JOIN fitquest.point_events p
        ON p.profile_id=h.profile_id AND p.day=h.day AND p.origin_key=h.id::text
        AND p.origin_type='habit' AND p.rule_key='demo'
    """).fetchall()
    if Counter(actual) != Counter((identities[r[0]], *r[1:]) for r in rows):
        raise ValueError("Diferencias de destino")
    for table in ("habit_entries", "point_events", "migration_records"):
        expected = sum(r[-1] is not None for r in rows) if table == "point_events" else len(rows)
        if db.execute("SELECT count(*) FROM fitquest."+table).fetchone()[0] != expected:
            raise ValueError("Conteos incorrectos")


def source(*, history=False, catalog=False, inspect_book=None):
    if os.name != "nt" or os.getenv("REQUESTS_CA_BUNDLE"):
        return read_sheet(history=history, catalog=catalog, inspect_book=inspect_book)
    import ssl
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as folder:
        bundle = Path(folder, "roots.pem")
        roots = ssl.create_default_context().get_ca_certs(binary_form=True)
        bundle.write_text("".join(map(ssl.DER_cert_to_PEM_cert, roots)), encoding="ascii")
        os.environ["REQUESTS_CA_BUNDLE"] = str(bundle)
        try:
            return read_sheet(history=history, catalog=catalog, inspect_book=inspect_book)
        finally:
            os.environ.pop("REQUESTS_CA_BUNDLE", None)


def read_sheet(*, history=False, catalog=False, inspect_book=None):
    import gspread
    from google.oauth2.service_account import Credentials
    from dotenv import dotenv_values

    root = Path(__file__).resolve().parents[1]
    env = {**dotenv_values(root / ".env"), **os.environ}
    scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly",
              "https://www.googleapis.com/auth/drive.metadata.readonly"]
    if env.get("GOOGLE_CREDENTIALS"):
        credentials = Credentials.from_service_account_info(
            json.loads(env["GOOGLE_CREDENTIALS"]), scopes=scopes)
    else:
        credentials = Credentials.from_service_account_file(
            root / env["GOOGLE_APPLICATION_CREDENTIALS"], scopes=scopes)
    client = gspread.authorize(credentials)
    client.set_timeout((8, 25))
    books = client.openall(env.get("SHEET_NAME", "Reto Fitness"))
    if len(books) != 1:
        raise ValueError("Se requiere una fuente inequívoca")
    if inspect_book is not None:
        return inspect_book(books[0])
    if catalog:
        selected = {}
        for tab in ("Logros","Retos","Recompensas","Castigos"):
            rows = books[0].worksheet(tab).get_all_values(value_render_option="UNFORMATTED_VALUE")
            names = [str(s).strip() for s in rows[0]]
            selected[tab] = [dict(zip(names, row)) for row in rows[1:] if any(x!="" for x in row)]
        return selected
    if history:
        return read_history(books[0])
    sheet = books[0].worksheet("Datos")
    rows = sheet.get("A1:F501", value_render_option="UNFORMATTED_VALUE")
    header = [str(x).strip().lower() for x in rows[0]] if rows else []
    if len(header) == 6 and header[3] == "valor (l)":
        header[3] = "valor"
    if header != [
            "usuario", "fecha", "hábito", "valor", "cumplido", "puntos"]:
        raise ValueError("Cabecera inesperada")
    return rows[1:]


def read_history(book, grids=None):
    """Solo tras autorización de lectura integral. No descargar los archivos enlazados."""
    expected = {
        "Datos": ("usuario", "fecha", "hábito", "valor", "cumplido", "puntos"),
        "Logros": ("id", "nombre"),
        "LogrosUsuario": ("usuario", "logroid", "fecha"),
        "Fotos": ("usuario", "fecha", "semana", "url", "nota", "tipo"),
    }
    result = {}
    for tab, columns in expected.items():
        grid = (grids[tab] if grids is not None else
                book.worksheet(tab).get_all_values(value_render_option="UNFORMATTED_VALUE"))
        header = [str(field).strip().lower() for field in grid[0]] if grid else []
        if tab == "Datos" and "valor (l)" in header:
            header[header.index("valor (l)")] = "valor"
        if any(header.count(field) != 1 for field in columns):
            raise ValueError("Cabecera inesperada")
        indexes = [header.index(field) for field in columns]
        result[tab] = [[row[i] if i < len(row) else "" for i in indexes]
                       for row in grid[1:] if any(value != "" for value in row)]
    result["LeaderboardTotal"] = (grids["LeaderboardTotal"] if grids is not None else
        book.worksheet("LeaderboardTotal").get_all_values(value_render_option="UNFORMATTED_VALUE"))[1:]
    return result


if __name__ == "__main__":
    try:
        rows = source()
        print("Lectura OK", len(rows), "filas. Candidatas",
              sum(len(r) == 6 and str(r[2]).lower() in ("lectura", "duolingo") for r in rows))
    except Exception as exc:
        print("TLS:", "CERTIFICATE_VERIFY_FAILED" in str(exc), "DNS:", "getaddrinfo" in str(exc))
        print("Lectura detenida", type(exc).__name__, getattr(exc, "code", ""),
              str(exc) if type(exc) is ValueError and str(exc) in
              ("Cabecera inesperada", "Se requiere una fuente inequívoca") else "")
        raise SystemExit(1)
