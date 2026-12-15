"""Ampliación atómica de 3D solo para las cuatro identidades de ensayo."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def upgrade():
    sql = ["""
SET LOCAL lock_timeout='5s';
DO $guard$
BEGIN
    PERFORM pg_advisory_xact_lock(273041);
    IF (SELECT count(*) FROM auth.users)<>4 OR (SELECT count(*) FROM fitquest.profiles)<>4
       OR (SELECT count(*) FROM fitquest.profiles p JOIN auth.users u ON p.id=u.id
           WHERE p.active AND u.email IN ('admin@fitquest.example','demo1@fitquest.example',
           'demo2@fitquest.example','demo3@fitquest.example'))<>4
       OR EXISTS (SELECT FROM fitquest.migration_records)
       OR EXISTS (SELECT FROM fitquest.ingredients)
       OR EXISTS (SELECT FROM fitquest.workout_sessions)
       OR EXISTS (SELECT FROM fitquest.meal_entries)
       OR EXISTS (SELECT FROM fitquest.goals)
       OR EXISTS (SELECT FROM fitquest.daily_logs WHERE day >= DATE '2027-01-01')
       OR NOT EXISTS (SELECT FROM pg_roles WHERE rolname='fq_dev_app' AND rolcanlogin
                      AND NOT rolsuper AND NOT rolbypassrls)
    THEN RAISE EXCEPTION 'Se necesita 3D de ensayo sin importaciones'; END IF;
END $guard$;
"""]
    for name in ("dev_features", "dev_modules"):
        fragment = (ROOT / "scripts" / (name+".sql")).read_text(encoding="utf8")
        _, start, body = fragment.partition("BEGIN;")
        body, end, tail = body.rpartition("COMMIT;")
        if not start or not end or tail.strip():
            raise ValueError("Fragmento incompleto")
        sql.append(body)
    catalog = json.loads((ROOT / "tests/meal_catalog.json").read_text(encoding="utf8"))
    # El catálogo no incluye cantidades de inventario personales.
    data = json.dumps(catalog, separators=(",", ":"))
    if "$catalog$" in data or "$seed$" in data:
        raise ValueError("Delimitador reservado")
    sql.append("""
DO $seed$
DECLARE
    data jsonb := $catalog$""" + data + """$catalog$;
    uid uuid; food jsonb; meal jsonb; macros jsonb; ids jsonb; iid uuid; rid uuid;
BEGIN
    FOR uid IN SELECT id FROM fitquest.profiles LOOP
        ids := '{}';
        FOR food IN SELECT jsonb_array_elements(data->'initialInventory') LOOP
            macros := food->'macrosPer100g';
            INSERT INTO fitquest.ingredients(profile_id,name,category,unit,energy,protein,carbs,fat)
            VALUES(uid,food->>'name',food->>'category',food->>'unit',(macros->>'calories')::numeric,
                (macros->>'protein')::numeric,(macros->>'carbs')::numeric,(macros->>'fat')::numeric)
            RETURNING id INTO iid;
            INSERT INTO fitquest.inventory_items VALUES(uid,iid,0);
            ids := ids || jsonb_build_object(food->>'id',iid);
        END LOOP;
        FOR meal IN SELECT jsonb_array_elements(data->'initialMeals') LOOP
            INSERT INTO fitquest.recipes(profile_id,name,category)
            VALUES(uid,meal->>'name',meal->>'category') RETURNING id INTO rid;
            INSERT INTO fitquest.recipe_ingredients(profile_id,recipe_id,ingredient_id,amount)
            SELECT uid,rid,(ids->>(i->>'invId'))::uuid,(i->>'amount')::numeric
            FROM jsonb_array_elements(meal->'ingredients') i;
        END LOOP;
    END LOOP;
    IF (SELECT count(*) FROM fitquest.competition_periods)<>6
       OR (SELECT count(*) FROM fitquest.recipes)<>36
       OR (SELECT count(*) FROM fitquest.ingredients)<>108
       OR (SELECT count(*) FROM fitquest.meal_slots)<>24
    THEN RAISE EXCEPTION 'Carga incompleta'; END IF;
END $seed$;
""")
    return "\n".join(sql)
