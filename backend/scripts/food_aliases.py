"""Add common-name aliases for everyday foods so the matcher does not rely on name similarity alone.

Targets are the shortest USDA name starting with the given prefix. Safe to re-run.
Run from the repo root:  python backend/scripts/food_aliases.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.models import Food, FoodAlias  # noqa: E402

ALIASES = {
    "Rice, white, long-grain, regular, enriched, cooked": ["rice", "white rice", "steamed rice", "boiled rice"],
    "Dal tadka (toor dal), homemade": ["dal", "cooked dal", "dal curry", "lentil curry"],
    "Apples, raw": ["apple", "apples"],
    "Oranges, raw, all commercial varieties": ["orange", "oranges"],
    "Mangos, raw": ["mango", "mangoes"],
    "Grapes, red or green": ["grapes", "grape"],
    "Chicken, broilers or fryers, breast, meat only, cooked, roasted": ["chicken", "chicken breast", "grilled chicken"],
    "Bread, whole-wheat, commercially prepared": ["bread", "brown bread", "whole wheat bread", "toast"],
    "Butter, salted": ["butter"],
    "Sugars, granulated": ["sugar"],
    "Peanut butter, smooth style, without salt": ["peanut butter"],
    "Cheese, cottage, creamed, large or small curd": ["cottage cheese"],
    "Cheese, mozzarella, whole milk": ["cheese"],
    "Fish, salmon, Atlantic, farmed, cooked, dry heat": ["salmon", "fish"],
    "Oil, soybean, salad or cooking": ["oil", "cooking oil", "vegetable oil"],
    "Tofu, raw, regular, prepared with calcium sulfate": ["tofu"],
    "Spinach, raw": ["spinach", "palak"],
    "Cucumber, with peel, raw": ["cucumber"],
    "Carrots, raw": ["carrot", "carrots", "gajar"],
    "Tomatoes, red, ripe, raw, year round average": ["tomato", "tomatoes"],
    "Onions, raw": ["onion", "onions", "pyaaz"],
}


def main() -> None:
    with SessionLocal() as db:
        added = 0
        for prefix, names in ALIASES.items():
            food = db.scalar(select(Food).where(Food.name.like(prefix + "%")).order_by(func.length(Food.name)).limit(1))
            if not food:
                print(f"! no food starting with {prefix!r}")
                continue
            for alias in names:
                if not db.scalar(select(FoodAlias).where(func.lower(FoodAlias.alias) == alias)):
                    db.add(FoodAlias(food_id=food.id, alias=alias))
                    added += 1
        db.commit()
        print(f"Added {added} aliases")


if __name__ == "__main__":
    main()
