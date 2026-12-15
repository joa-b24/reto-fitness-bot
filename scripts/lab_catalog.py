"""Catálogo alimentario de referencia, sin las existencias del documento original."""
import json
from pathlib import Path


def seed(db):
    source = Path(__file__).resolve().parents[1] / "tests/meal_catalog.json"
    data = json.loads(source.read_text(encoding="utf8"))
    with db.transaction():
        for uid, in db.execute("SELECT id FROM fitquest.profiles"):
            identifiers = {}
            for food in data["initialInventory"]:
                m = food["macrosPer100g"]
                ident = db.execute("""
                    INSERT INTO fitquest.ingredients(profile_id,name,category,unit,energy,protein,carbs,fat)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id
                """,(uid,food["name"],food["category"],food["unit"],m["calories"],
                     m["protein"],m["carbs"],m["fat"])).fetchone()[0]
                identifiers[food["id"]] = ident
                db.execute("INSERT INTO fitquest.inventory_items VALUES (%s,%s,0)",(uid,ident))
            for recipe in data["initialMeals"]:
                rid = db.execute("INSERT INTO fitquest.recipes(profile_id,name,category) "
                                 "VALUES (%s,%s,%s) RETURNING id",
                                 (uid,recipe["name"],recipe["category"])).fetchone()[0]
                for ing in recipe["ingredients"]:
                    db.execute("INSERT INTO fitquest.recipe_ingredients VALUES (%s,%s,%s,%s)",
                               (uid,rid,identifiers[ing["invId"]],ing["amount"]))
