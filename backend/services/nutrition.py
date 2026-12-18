"""Catálogo y plan semanal por participante. Las existencias se cambian manualmente."""
from datetime import time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.repositories.dev_postgres import InvalidRecord
from . import daily_goals
from .lab_values import identifier, label, number, log_day
from .diary import parse_day, patch_day

NUTRIENTS = ("energy","protein","carbs","fat")


def macros(parts):
    totals = {key: Decimal(0) for key in NUTRIENTS}
    for part in parts:
        factor = Decimal(str(part["amount"])) / (1 if part["unit"]=="unidad" else 100)
        for key in totals:
            totals[key] += Decimal(str(part[key])) * factor
    return {key:int(value.quantize(Decimal(1),rounding=ROUND_HALF_UP)) for key,value in totals.items()}


def menu(records):
    with records.db.cursor(row_factory=dict_row) as cur:
        recipes = cur.execute("SELECT id,name,category FROM fitquest.recipes WHERE profile_id=%s "
                              "AND NOT archived ORDER BY category,name",(records.uid,)).fetchall()
        parts = cur.execute("""
            SELECT ri.recipe_id,ri.ingredient_id AS id,ri.amount::float,i.name,i.unit,
                   i.energy::float,i.protein::float,i.carbs::float,i.fat::float
            FROM fitquest.recipe_ingredients ri JOIN fitquest.ingredients i
            ON i.profile_id=ri.profile_id AND i.id=ri.ingredient_id
            WHERE ri.profile_id=%s ORDER BY i.name
        """,(records.uid,)).fetchall()
        for recipe in recipes:
            items = [part for part in parts if part["recipe_id"]==recipe["id"]]
            recipe["parts"] = [{k:str(v) if k=="id" else v for k,v in part.items() if k!="recipe_id"}
                               for part in items]
            recipe["macros"] = macros(items)
            recipe["id"] = str(recipe["id"])
        return recipes


# La agenda y el calendario leen el mismo horario individual.
SLOT_TIME = "coalesce((prefs.habits->-1->'_settings'->'meal_times'->>s.id::text)::time,s.scheduled_time)"


def load(records, day):
    monday = day - timedelta(days=day.weekday())
    params = records.uid,monday,monday+timedelta(days=6)
    with records.db.cursor(row_factory=dict_row) as cur:
        inventory = cur.execute("""
            SELECT i.id,i.name,i.unit,i.category,i.energy::float,i.protein::float,i.carbs::float,i.fat::float,
                   stock.amount::float FROM fitquest.ingredients i JOIN fitquest.inventory_items stock
                   ON i.profile_id=stock.profile_id AND i.id=stock.ingredient_id
            WHERE i.profile_id=%s AND NOT i.archived ORDER BY i.category,i.name
        """,(records.uid,)).fetchall()
        slots = cur.execute(f"""SELECT s.id,s.label,to_char({SLOT_TIME},'HH24:MI') AS time
            FROM fitquest.meal_slots s LEFT JOIN fitquest.diary_preferences prefs USING (profile_id)
            WHERE s.profile_id=%s ORDER BY {SLOT_TIME},s.id""", (records.uid,)).fetchall()
        plan = cur.execute("SELECT id,day::text,slot_id,recipe_id FROM fitquest.planned_meals WHERE "
                           "profile_id=%s AND day BETWEEN %s AND %s AND NOT cancelled",params).fetchall()
        eaten = cur.execute("SELECT day::text,slot_id,snapshot FROM fitquest.meal_entries WHERE "
                            "profile_id=%s AND day BETWEEN %s AND %s AND consumed",params).fetchall()
        targets = cur.execute("SELECT energy,protein,carbs,fat FROM fitquest.nutrition_targets "
                              "WHERE profile_id=%s AND validity @> %s::date",(records.uid,day)).fetchone()
        bounds = {k:[float(r.lower),float(r.upper)] for k,r in (targets or {}).items() if r and r.lower is not None and r.upper is not None}
        return dict(monday=monday.isoformat(),slots=slots,inventory=inventory,recipes=menu(records),
                    planned=plan,eaten=eaten,targets=bounds)


def save(records, today, body, *, defer=False, recipes=None):
    db, uid = records.db, records.uid
    action = body.get("action")
    key = identifier(body["id"]) if body.get("id") else None
    if action=="targets":
        from psycopg.types.range import Range
        if "times" in body:
            times = body["times"]
            own = {str(row[0]) for row in db.execute(
                "SELECT id FROM fitquest.meal_slots WHERE profile_id=%s",(uid,))}
            if not isinstance(times,dict) or set(times)!=own:
                raise InvalidRecord()
            for raw in times.values():
                try:
                    if len(raw)!=5 or time.fromisoformat(raw).isoformat(timespec="minutes")!=raw:
                        raise InvalidRecord()
                except (TypeError,ValueError):
                    raise InvalidRecord() from None
            items,meta = daily_goals.read(records,lock=True)
            meta["meal_times"] = times
            daily_goals.store(records,items,meta)
        intervals = []
        for name in NUTRIENTS:
            pair = body.get(name)
            if not isinstance(pair,list) or len(pair)!=2 or number(pair[0])>=number(pair[1]):
                raise InvalidRecord()
            intervals.append(Range(Decimal(str(pair[0])),Decimal(str(pair[1])),bounds="[]"))
        updated = db.execute("UPDATE fitquest.nutrition_targets SET energy=%s,protein=%s,carbs=%s,fat=%s "
                   "WHERE profile_id=%s AND validity @> %s::date", (*intervals,uid,today))
        if not updated.rowcount:
            db.execute("""INSERT INTO fitquest.nutrition_targets(profile_id,validity,energy,protein,carbs,fat)
                          VALUES (%s,daterange(%s,NULL),%s,%s,%s,%s)""", (uid,today,*intervals))
    elif action=="ingredient":
        amount,unit = number(body.get("amount")),body.get("unit")
        if unit not in ("g","ml","unidad"):
            raise InvalidRecord()
        params = (label(body.get("name")),label(body.get("category")),unit,
                  *(number(body.get(field)) for field in NUTRIENTS))
        if key:
            if not db.execute("""
                UPDATE fitquest.ingredients SET name=%s,category=%s,unit=%s,energy=%s,protein=%s,carbs=%s,fat=%s
                WHERE profile_id=%s AND id=%s AND unit=%s AND NOT archived
            """,(*params,uid,key,unit)).rowcount:
                raise InvalidRecord()
        else:
            key = db.execute("INSERT INTO fitquest.ingredients(profile_id,name,category,unit,energy,protein,carbs,fat) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",(uid,*params)).fetchone()[0]
        db.execute("INSERT INTO fitquest.inventory_items VALUES (%s,%s,%s) ON CONFLICT (profile_id,ingredient_id) "
                   "DO UPDATE SET amount=excluded.amount",(uid,key,amount))
    elif action=="recipe":
        name, category = label(body.get("name")),label(body.get("category"))
        parts = body.get("parts")
        if not isinstance(parts,list) or not 1<=len(parts)<=100:
            raise InvalidRecord()
        if key:
            if not db.execute("UPDATE fitquest.recipes SET name=%s,category=%s "
                              "WHERE profile_id=%s AND id=%s AND NOT archived",(name,category,uid,key)).rowcount:
                raise InvalidRecord()
            db.execute("DELETE FROM fitquest.recipe_ingredients WHERE profile_id=%s AND recipe_id=%s",(uid,key))
        else:
            key = db.execute("INSERT INTO fitquest.recipes(profile_id,name,category) "
                             "VALUES (%s,%s,%s) RETURNING id",(uid,name,category)).fetchone()[0]
        used = set()
        for part in parts:
            if not isinstance(part,dict):
                raise InvalidRecord()
            ing = identifier(part.get("id"))
            if ing in used or not db.execute("""
                INSERT INTO fitquest.recipe_ingredients(profile_id,recipe_id,ingredient_id,amount)
                SELECT profile_id,%s,id,%s FROM fitquest.ingredients WHERE id=%s AND profile_id=%s AND NOT archived
            """,(key,number(part.get("amount"),0.0001),ing,uid)).rowcount:
                raise InvalidRecord()
            used.add(ing)
    elif action=="archiveFood":
        if not db.execute("""
            UPDATE fitquest.ingredients SET archived=true WHERE profile_id=%s AND id=%s AND NOT EXISTS (
             SELECT FROM fitquest.recipe_ingredients x JOIN fitquest.recipes r ON r.id=x.recipe_id
             AND r.profile_id=x.profile_id WHERE x.profile_id=%s AND x.ingredient_id=%s AND NOT r.archived)
        """,(uid,key,uid,key)).rowcount:
            raise InvalidRecord()
    elif action=="archiveRecipe":
        db.execute("UPDATE fitquest.recipes SET archived=true WHERE profile_id=%s AND id=%s",(uid,key))
        db.execute("UPDATE fitquest.planned_meals SET cancelled=true WHERE profile_id=%s AND recipe_id=%s",(uid,key))
    elif action in ("place","consume"):
        day = parse_day(body.get("day"))
        slot = identifier(body.get("slot"))
        if not db.execute("SELECT id FROM fitquest.meal_slots WHERE profile_id=%s AND id=%s",(uid,slot)).fetchone():
            raise InvalidRecord()
        if key and recipes is None:
            recipes = menu(records)
        recipe = next((r for r in recipes if r["id"]==str(key)),None) if key else None
        if key and not recipe:
            raise InvalidRecord()
        args = uid,day,slot
        if action=="place":
            if not key:
                db.execute("UPDATE fitquest.planned_meals SET cancelled=true WHERE profile_id=%s "
                           "AND day=%s AND slot_id=%s",args)
            else:
                db.execute("""
                    INSERT INTO fitquest.planned_meals(profile_id,day,slot_id,recipe_id) VALUES (%s,%s,%s,%s)
                    ON CONFLICT(profile_id,day,slot_id) DO UPDATE SET recipe_id=excluded.recipe_id,cancelled=false
                """,(*args,key))
        else:
            if not defer:
                db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{uid}/{day}",))
                log_day(db,uid,day,today)
                db.execute("UPDATE fitquest.daily_logs SET updated_at=clock_timestamp() WHERE profile_id=%s AND day=%s",
                           (uid,day))
            planned = db.execute("SELECT id,recipe_id FROM fitquest.planned_meals WHERE profile_id=%s "
                                 "AND day=%s AND slot_id=%s AND NOT cancelled",args).fetchone()
            if body.get("marked") is True and not key:
                recipe = dict(id=None, name="Comida marcada", macros=dict.fromkeys(NUTRIENTS, 0))
            if not recipe:
                db.execute("UPDATE fitquest.meal_entries SET consumed=false WHERE profile_id=%s "
                           "AND day=%s AND slot_id=%s",args)
            else:
                recipe["planned_recipe"] = str(planned[1]) if planned else None
                db.execute("""
                    INSERT INTO fitquest.meal_entries(profile_id,day,slot_id,planned_id,recipe_id,snapshot)
                    VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT(profile_id,day,slot_id)
                    DO UPDATE SET consumed=true,planned_id=excluded.planned_id,
                                  recipe_id=excluded.recipe_id,snapshot=excluded.snapshot
                """,(*args,planned[0] if planned else None,key,Jsonb(recipe)))
            if not defer:
                patch_day(records,day,today,totals(db,uid,day),None,derived="meals")
    else:
        raise InvalidRecord()


def totals(db,uid,day):
    details = db.execute("SELECT details FROM fitquest.daily_logs WHERE profile_id=%s AND day=%s",
                         (uid,day)).fetchone()[0]
    meals = [r[0] for r in db.execute("SELECT snapshot FROM fitquest.meal_entries WHERE profile_id=%s "
                                      "AND day=%s AND consumed", (uid,day))]
    values = consumed_macros(meals, details)
    return {"comidas": len(meals), "calorias": values["energy"], "proteina": values["protein"]}


def consumed_macros(meals, details):
    extra = details.get("extra", {})
    overrides = details.get("overrides", {})
    result = {}
    for key in NUTRIENTS:
        total = sum(m["macros"][key] for m in meals)
        calculated = round(total+extra.get(key,0),3) if any(m["id"] for m in meals) or key in extra else None
        result[key] = overrides.get(key,calculated)
    return result
