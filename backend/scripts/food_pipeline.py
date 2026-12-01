"""Food pipeline (B12-B14): ingest USDA SR Legacy (per 100 g), source/licence/URL on every row, aliases and measures.

Run from the repo root:  python backend/scripts/food_pipeline.py
Requires the 'USDA FoodData Central' source to be approved (see review.py approve-source).
"""
import csv
import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests  # noqa: E402
from sqlalchemy import func, select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import DataSource, Food, FoodAlias, ServingMeasure  # noqa: E402
from app.services.embeddings import embed  # noqa: E402

SOURCE_NAME = "USDA FoodData Central"
ZIP_URL = "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip"
DETAIL_URL = "https://fdc.nal.usda.gov/fdc-app.html#/food-details/{id}/nutrients"

# USDA nutrient numbers
NUTRIENTS = {"208": "energy_kcal", "203": "protein_g", "205": "carbs_g", "204": "fat_g", "291": "fibre_g"}

# Common Indian names mapped to the USDA description they should resolve to (first ILIKE match).
# USDA has no entries for most home-cooked dishes; those fall through to the LLM fallback.
ALIASES = {
    "atta": "Wheat flour, whole-grain (Includes foods for USDA's Food Distribution Program)",
    "whole wheat flour": "Wheat flour, whole-grain (Includes foods for USDA's Food Distribution Program)",
    "maida": "Wheat flour, white, all-purpose, enriched, bleached",
    "chawal": "Rice, white, long-grain, regular, enriched, cooked",
    "cooked rice": "Rice, white, long-grain, regular, enriched, cooked",
    "dahi": "Yogurt, plain, whole milk",
    "curd": "Yogurt, plain, whole milk",
    "doodh": "Milk, whole, 3.25% milkfat, with added vitamin D",
    "milk": "Milk, whole, 3.25% milkfat, with added vitamin D",
    "ghee": "Butter oil, anhydrous",
    "moong dal": "Mung beans, mature seeds, cooked, boiled, without salt",
    "toor dal": "Pigeon peas (red gram), mature seeds, cooked, boiled, without salt",
    "masoor dal": "Lentils, mature seeds, cooked, boiled, without salt",
    "chana": "Chickpeas (garbanzo beans, bengal gram), mature seeds, cooked, boiled, without salt",
    "rajma": "Beans, kidney, all types, mature seeds, cooked, boiled, without salt",
    "egg": "Egg, whole, cooked, hard-boiled",
    "boiled egg": "Egg, whole, cooked, hard-boiled",
    "banana": "Bananas, raw",
    "potato": "Potatoes, boiled, cooked in skin, flesh, without salt",
    "oats": "Cereals, oats, regular and quick, not fortified, dry",
    "peanuts": "Peanuts, all types, raw",
    "almonds": "Nuts, almonds",
}

# Typical household measures in grams (cooked/prepared foods); verify before relying on them.
HOUSEHOLD = {
    "Rice, white, long-grain, regular, enriched, cooked": [("1 katori", 150)],
    "Mung beans, mature seeds, cooked, boiled, without salt": [("1 katori", 150)],
    "Pigeon peas (red gram), mature seeds, cooked, boiled, without salt": [("1 katori", 150)],
    "Lentils, mature seeds, cooked, boiled, without salt": [("1 katori", 150)],
    "Yogurt, plain, whole milk": [("1 katori", 150)],
    "Milk, whole, 3.25% milkfat, with added vitamin D": [("1 glass", 240)],
}


def read_csv(zf: zipfile.ZipFile, name: str):
    member = next(n for n in zf.namelist() if n.endswith("/" + name))
    with zf.open(member) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


def main() -> None:
    init_db()
    with SessionLocal() as db:
        source = db.scalar(select(DataSource).where(DataSource.name == SOURCE_NAME))
        if not source or source.status != "approved":
            sys.exit(f"Source '{SOURCE_NAME}' is not approved. Confirm its licence, then run review.py approve-source.")
        if db.scalar(select(func.count(Food.id)).where(Food.source_id == source.id)):
            sys.exit("Foods already ingested for this source.")

        print("Downloading SR Legacy...")
        zf = zipfile.ZipFile(io.BytesIO(requests.get(ZIP_URL, timeout=120).content))

        nutrient_ids = {r["id"]: NUTRIENTS[r["nutrient_nbr"]] for r in read_csv(zf, "nutrient.csv") if r["nutrient_nbr"] in NUTRIENTS}
        foods = {r["fdc_id"]: r["description"] for r in read_csv(zf, "food.csv")}
        values: dict[str, dict[str, float]] = {}
        for r in read_csv(zf, "food_nutrient.csv"):
            col = nutrient_ids.get(r["nutrient_id"])
            if col and r["amount"]:
                values.setdefault(r["fdc_id"], {})[col] = float(r["amount"])

        # Energy, protein, carbs and fat are mandatory; fibre defaults to 0.
        keep = [i for i in foods if all(k in values.get(i, {}) for k in ("energy_kcal", "protein_g", "carbs_g", "fat_g"))]
        print(f"{len(keep)} of {len(foods)} foods have complete macros; embedding...")

        vectors: list[list[float]] = []
        for i in range(0, len(keep), 256):
            vectors += embed([foods[k] for k in keep[i:i + 256]])

        rows: dict[str, Food] = {}
        for fdc_id, vec in zip(keep, vectors):
            v = values[fdc_id]
            rows[fdc_id] = Food(
                name=foods[fdc_id], source_id=source.id, source_ref=fdc_id, source_url=DETAIL_URL.format(id=fdc_id),
                energy_kcal=v["energy_kcal"], protein_g=v["protein_g"], carbs_g=v["carbs_g"], fat_g=v["fat_g"],
                fibre_g=v.get("fibre_g", 0.0), embedding=vec,
            )
        db.add_all(rows.values())
        db.flush()

        units = {r["id"]: r["name"] for r in read_csv(zf, "measure_unit.csv")}
        n_measures = 0
        for r in read_csv(zf, "food_portion.csv"):
            food = rows.get(r["fdc_id"])
            grams = float(r["gram_weight"] or 0)
            if not food or grams <= 0:
                continue
            unit = units.get(r.get("measure_unit_id", ""), "")
            unit = "" if unit == "undetermined" else unit
            label = " ".join(x for x in (r["amount"].rstrip("0").rstrip("."), unit, r.get("modifier", "") or r.get("portion_description", "")) if x)
            db.add(ServingMeasure(food_id=food.id, label=label[:100], grams=grams))
            n_measures += 1

        by_name = {f.name: f for f in rows.values()}
        n_alias = 0
        for alias, target in ALIASES.items():
            food = by_name.get(target)
            if not food:
                print(f"  ! alias {alias!r}: no USDA record named {target!r}")
                continue
            db.add(FoodAlias(food_id=food.id, alias=alias))
            n_alias += 1
        for target, measures in HOUSEHOLD.items():
            if target in by_name:
                for label, grams in measures:
                    db.add(ServingMeasure(food_id=by_name[target].id, label=label, grams=grams))
        db.commit()
        print(f"Ingested {len(rows)} foods, {n_measures} USDA measures, {n_alias} aliases")


if __name__ == "__main__":
    main()
