"""Ingest the target exercises and media from Free Exercise DB without any LLM call (B5-B7).

AI-written sections (setup, mistakes, tips, safety) are filled afterwards by exercise_sections.py.
Run from the repo root:  python backend/scripts/exercise_ingest.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402
from sqlalchemy import select  # noqa: E402

import exercise_pipeline as ep  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.models import DataSource, Exercise, ExerciseMedia  # noqa: E402


def main() -> None:
    dataset = requests.get(ep.DATA_URL, timeout=60).json()
    init_db()
    with SessionLocal() as db:
        source = db.scalar(select(DataSource).where(DataSource.name == ep.SOURCE_NAME))
        if not source or source.status != "approved":
            sys.exit(f"Source '{ep.SOURCE_NAME}' is not approved.")
        seen: set[str] = set()
        for target in ep.TARGETS:
            ex = ep.pick(dataset, target)
            if not ex or ex["id"] in seen:
                print(f"! no unique match for {target!r}")
                continue
            seen.add(ex["id"])
            slug = ep.slugify(ex["name"])
            if db.scalar(select(Exercise).where(Exercise.slug == slug)):
                print(f"= {ex['name']} exists")
                continue
            steps = ex.get("instructions", [])
            row = Exercise(
                slug=slug, name=ex["name"], category=ex.get("category") or "", equipment=ex.get("equipment") or "",
                primary_muscles=ex.get("primaryMuscles", []), secondary_muscles=ex.get("secondaryMuscles", []),
                execution="\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)),
                source_id=source.id, source_url=f"{ep.SOURCE_PAGE}/tree/main/exercises/{ex['id']}",
                ai_filled_sections=[], check_report={}, review_status="draft",
            )
            for img in ex.get("images", []):
                url = f"{ep.BASE}/exercises/{img}"
                if requests.head(url, timeout=20).status_code != 200:
                    continue
                row.media.append(ExerciseMedia(
                    url=url, media_type="image", source_id=source.id,
                    license="Unlicense (as stated by Free Exercise DB; image provenance unverified)",
                    attribution=source.attribution_text,
                ))
            db.add(row)
            db.commit()
            print(f"+ {row.name}: {len(steps)} steps, {len(row.media)} media")


if __name__ == "__main__":
    main()
