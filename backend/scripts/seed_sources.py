"""Seeds the data-source register. Run from the repo root: python backend/scripts/seed_sources.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import DataSource  # noqa: E402

SOURCES = [
    dict(
        name="Free Exercise DB",
        url="https://github.com/yuhonas/free-exercise-db",
        license="Unlicense (public domain)",
        attribution_text="Free Exercise DB by yuhonas and contributors.",
        status="approved",
        notes="Licence confirmed in repo. Images derive from wrkout/exercises.json; spot-check provenance before shipping media.",
    ),
    dict(
        name="Open Food Facts",
        url="https://world.openfoodfacts.org/data",
        license="ODbL 1.0 (database), DbCL 1.0 (contents), CC BY-SA 3.0 (images)",
        attribution_text="Data from Open Food Facts (openfoodfacts.org), licensed under ODbL.",
        status="approved",
        notes="Confirmed on terms-of-use page. Attribution with link and share-alike for derived databases are required. Packaged products only; weak for home-cooked Indian dishes.",
    ),
    dict(
        name="USDA FoodData Central",
        url="https://fdc.nal.usda.gov/download-datasets",
        license="To verify (believed public domain / CC0)",
        attribution_text="Source: U.S. Department of Agriculture, FoodData Central.",
        status="pending",
        notes="Licence text not confirmed on the fetched pages. Verify before ingesting. Prefer Foundation Foods and SR Legacy.",
    ),
    dict(
        name="wger",
        url="https://wger.de",
        license="To verify (exercise content believed CC BY-SA)",
        attribution_text="Exercise data from wger (wger.de).",
        status="pending",
        notes="Licence page could not be fetched. Verify per-item licence and attribution before use.",
    ),
    dict(
        name="Wikipedia",
        url="https://en.wikipedia.org",
        license="CC BY-SA 4.0",
        attribution_text="Adapted from Wikipedia articles, licensed under CC BY-SA 4.0.",
        status="approved",
        notes="Reference text for library drafts. Share-alike applies to derived articles; keep per-article links.",
    ),
    dict(
        name="ICMR-NIN Indian Food Composition Tables",
        url="https://www.nin.res.in",
        license="Not clearly open",
        attribution_text="",
        status="rejected",
        notes="Excluded under the open-data-only rule unless an open licence is confirmed.",
    ),
]


def main() -> None:
    init_db()
    with SessionLocal() as db:
        for s in SOURCES:
            existing = db.scalar(select(DataSource).where(DataSource.name == s["name"]))
            if existing:
                for k, v in s.items():
                    setattr(existing, k, v)
            else:
                db.add(DataSource(**s))
        db.commit()
    print(f"Seeded {len(SOURCES)} sources")


if __name__ == "__main__":
    main()
