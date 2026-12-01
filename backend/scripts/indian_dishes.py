"""Add common Indian home-cooked dishes as foods, calculated from USDA ingredient rows (B14).

Per-100g values = sum of ingredient nutrients / finished weight * 100. Quantities and finished weights
are typical home-recipe estimates, so every dish is labelled as a recipe estimate, not a lab value.
Run from the repo root:  python backend/scripts/indian_dishes.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.models import DataSource, Food, FoodAlias, ServingMeasure  # noqa: E402
from app.services.embeddings import embed  # noqa: E402

SOURCE_NAME = "Recipe estimates (calculated from USDA ingredients)"
ATTA = "Wheat flour, whole-grain (Includes foods for USDA's Food Distribution Program)"
OIL = "Oil, soybean, salad or cooking"
GHEE = "Butter oil, anhydrous"
ONION, TOMATO, GARLIC, GINGER = "Onions, raw", "Tomatoes, red, ripe, raw, year round average", "Garlic, raw", "Ginger root, raw"
TURMERIC, CUMIN = "Spices, turmeric, ground", "Spices, cumin seed"
TOOR = "Pigeon peas (red gram), mature seeds, cooked, boiled, without salt"
RAJMA = "Beans, kidney, all types, mature seeds, cooked, boiled, without salt"
CHANA = "Chickpeas (garbanzo beans, bengal gram), mature seeds, cooked, boiled, without salt"

# name, [(USDA ingredient, grams)], finished weight g, aliases, [(measure label, grams)]
DISHES = [
    # Mung beans stand in for urad dal, which USDA does not list.
    ("Idli (steamed rice and lentil cake), homemade", [("Rice, white, long-grain, regular, raw, enriched", 133), ("Mung beans, mature seeds, raw", 67)], 480,
     ["idli", "idly", "steamed idli"], [("1 idli", 40)]),
    ("Chapati (roti), homemade, plain", [(ATTA, 100)], 135,
     ["chapati", "roti", "phulka", "plain roti"], [("1 chapati", 40)]),
    ("Paratha, homemade, plain with ghee", [(ATTA, 100), (GHEE, 10)], 140,
     ["paratha", "plain paratha"], [("1 paratha", 70)]),
    ("Dal tadka (toor dal), homemade", [(TOOR, 300), (ONION, 50), (TOMATO, 60), (OIL, 10), (GHEE, 5), (GARLIC, 5), (CUMIN, 1), (TURMERIC, 1)], 420,
     ["dal tadka", "dal fry", "toor dal tadka"], [("1 katori", 150)]),
    ("Rajma masala, homemade", [(RAJMA, 250), (ONION, 80), (TOMATO, 100), (OIL, 12), (GARLIC, 6), (GINGER, 5), (TURMERIC, 1)], 400,
     ["rajma masala", "rajma curry"], [("1 katori", 150)]),
    ("Chole (chana masala), homemade", [(CHANA, 250), (ONION, 80), (TOMATO, 100), (OIL, 12), (GARLIC, 6), (GINGER, 5), (TURMERIC, 1)], 400,
     ["chole", "chana masala", "chickpea curry"], [("1 katori", 150)]),
    ("Aloo sabzi (dry potato curry), homemade", [("Potatoes, flesh and skin, raw", 300), (OIL, 12), (ONION, 40), (TOMATO, 40), (TURMERIC, 1)], 330,
     ["aloo sabzi", "aloo ki sabzi", "potato sabzi"], [("1 katori", 120)]),
    ("Vegetable khichdi, homemade", [("Rice, white, long-grain, regular, raw, enriched", 60), ("Mung beans, mature seeds, raw", 40), ("Peas, green, raw", 30), ("Carrots, raw", 30), (GHEE, 8)], 460,
     ["khichdi", "vegetable khichdi", "moong dal khichdi"], [("1 katori", 180)]),
    ("Upma (semolina), homemade", [("Semolina, enriched", 60), (OIL, 10), (ONION, 40), ("Carrots, raw", 20), ("Peas, green, raw", 15)], 300,
     ["upma", "rava upma", "suji upma"], [("1 katori", 150)]),
    ("Masala omelette (2 eggs), homemade", [("Egg, whole, raw, fresh", 100), (ONION, 20), (TOMATO, 15), (OIL, 5)], 130,
     ["masala omelette", "omelette", "egg omelette"], [("1 omelette (2 eggs)", 130)]),
]


def main() -> None:
    with SessionLocal() as db:
        source = db.scalar(select(DataSource).where(DataSource.name == SOURCE_NAME))
        if not source:
            source = DataSource(
                name=SOURCE_NAME, url="https://fdc.nal.usda.gov/", license="Derived from USDA FoodData Central (CC0 1.0)",
                attribution_text="Typical home recipes; nutrients calculated from USDA FoodData Central ingredient values.",
                status="approved", notes="Estimates for typical home-cooked dishes; actual values vary with recipe and portion.",
            )
            db.add(source)
            db.flush()

        todo = [d for d in DISHES if not db.scalar(select(Food).where(Food.name == d[0]))]
        vectors = embed([d[0] for d in todo]) if todo else []
        for (name, ingredients, final_g, aliases, measures), vec in zip(todo, vectors):
            tot = dict(energy_kcal=0.0, protein_g=0.0, carbs_g=0.0, fat_g=0.0, fibre_g=0.0)
            for ing, grams in ingredients:
                row = db.scalar(select(Food).where(Food.name == ing))
                if not row:
                    sys.exit(f"Missing USDA ingredient: {ing!r}")
                for k in tot:
                    tot[k] += getattr(row, k) * grams / 100
            per100 = {k: round(v * 100 / final_g, 1) for k, v in tot.items()}
            food = Food(name=name, source_id=source.id, source_ref="recipe", source_url=source.url, embedding=vec, **per100)
            db.add(food)
            db.flush()
            db.add_all(FoodAlias(food_id=food.id, alias=a) for a in aliases)
            db.add_all(ServingMeasure(food_id=food.id, label=label, grams=g) for label, g in measures)
            print(f"+ {name}: {per100}")
        db.commit()


if __name__ == "__main__":
    main()
