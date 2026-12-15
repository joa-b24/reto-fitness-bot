"""Adaptación del catálogo anterior. No contiene datos de cuentas ni envía mensajes."""
from decimal import Decimal
from psycopg.types.json import Jsonb


def install_catalog(db, sheets):
    """Alta por código estable. La edición posterior corresponde a la administradora."""
    counts = {}
    with db.transaction():
        for tab,kind in (("Logros","achievement"),("Retos","challenge"),
                         ("Recompensas","reward"),("Castigos","consequence")):
            count, keys = 0, set()
            for row in sheets[tab]:
                key, title = str(row["ID"]).strip(), row["Nombre"].strip()
                if not key or key in keys or not title:
                    raise ValueError("Catálogo incompleto o repetido")
                keys.add(key)
                desc = row.get("Descripción","")
                if kind=="achievement":
                    rules = dict(tipo=row["Tipo"].strip().lower(), criterio=row.get("Criterio",""),
                                 valor_req=row.get("Valor requerido",row.get("Valor")),
                                 descripcion=desc, categoria=row.get("Categoría",""))
                    if rules["tipo"] in ("puntos","retos","habitos"):
                        rules["valor"]=rules["valor_req"]
                    points = Decimal(str(row.get("Puntos extra",row.get("Puntos")) or 0))
                    query = db.execute("""INSERT INTO fitquest.achievements(code,title,rules,points)
                        VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING""",(key,title,Jsonb(rules),points))
                elif kind=="challenge":
                    variant = {"semanal":"weekly","mini":"mini"}[row["Tipo"].strip().lower()]
                    query = db.execute("""INSERT INTO fitquest.challenges(code,kind,title,description,points)
                        VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                        (key,variant,title,desc,Decimal(str(row["Puntos"]))))
                else:
                    db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",(kind+":"+key,))
                    query = db.execute("""INSERT INTO fitquest.reward_catalog(kind,label,details)
                        SELECT %s,%s,%s WHERE NOT EXISTS (SELECT FROM fitquest.reward_catalog
                            WHERE kind=%s AND details->>'code'=%s)""",
                        (kind,title,Jsonb(dict(code=key,source=row)),kind,key))
                count += query.rowcount
            counts[tab] = count
    return counts


def restore_unlocks(db, rows):
    """Tras resolver identidades, importar desbloqueos sin generar movimientos."""
    count = 0
    with db.transaction():
        for uid, code, earned_on in rows:
            inserted = db.execute("""INSERT INTO fitquest.user_achievements
                (profile_id,achievement_code,earned_on) VALUES (%s,%s,%s)
                ON CONFLICT DO NOTHING""", (uid,code,earned_on)).rowcount
            if not inserted and not db.execute("""SELECT 1 FROM fitquest.user_achievements
                WHERE profile_id=%s AND achievement_code=%s AND earned_on=%s""",
                (uid,code,earned_on)).fetchone():
                raise ValueError("Fecha de desbloqueo incompatible con el historial")
            count += inserted
    return count
