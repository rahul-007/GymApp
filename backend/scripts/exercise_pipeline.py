"""Exercise pipeline (B5-B9): select ~30 beginner exercises from Free Exercise DB, ingest with media,
fill missing sections with AI drafts, run checks and critic. Everything is stored as 'draft'.

Run from the repo root:  python backend/scripts/exercise_pipeline.py [--dry-run]
Human review and publishing (B10-B11) happen in review.py.
"""
import argparse
import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests  # noqa: E402
from pydantic import BaseModel  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import DataSource, Exercise, ExerciseMedia  # noqa: E402
from app.services import content, llm  # noqa: E402

SOURCE_NAME = "Free Exercise DB"
BASE = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main"
DATA_URL = f"{BASE}/dist/exercises.json"
SOURCE_PAGE = "https://github.com/yuhonas/free-exercise-db"

# Target names are matched fuzzily against the dataset; grouped by muscle group.
TARGETS = [
    # chest
    "Barbell Bench Press", "Dumbbell Bench Press", "Pushups", "Dumbbell Flyes", "Incline Dumbbell Press",
    # back
    "Wide-Grip Lat Pulldown", "Seated Cable Rows", "Bent Over Barbell Row", "One-Arm Dumbbell Row", "Hyperextensions (Back Extensions)",
    # shoulders
    "Dumbbell Shoulder Press", "Side Lateral Raise", "Face Pull", "Front Dumbbell Raise",
    # triceps
    "Triceps Pushdown", "Standing Dumbbell Triceps Extension", "Triceps Overhead Extension with Rope",
    "Reverse Grip Triceps Pushdown", "Lying Dumbbell Tricep Extension", "Tricep Dumbbell Kickback",
    "Push-Ups - Close Triceps Position", "Bench Dips",
    # arms
    "Dumbbell Bicep Curl", "Barbell Curl", "Hammer Curls", "Concentration Curls", "Incline Dumbbell Curl",
    "EZ-Bar Curl", "Standing Biceps Cable Curl", "Machine Bicep Curl",
    # forearms
    "Seated Dumbbell Palms-Up Wrist Curl", "Seated Dumbbell Palms-Down Wrist Curl",
    # legs
    "Barbell Squat", "Goblet Squat", "Leg Press", "Lying Leg Curls", "Leg Extensions", "Standing Calf Raises", "Dumbbell Lunges",
    # glutes
    "Barbell Glute Bridge", "Romanian Deadlift", "Barbell Hip Thrust",
    # core
    "Plank", "Crunches",
]

SECTIONS = ["setup", "common_mistakes", "technique_tips", "safety_notes"]


class Fill(BaseModel):
    setup: str
    common_mistakes: str
    technique_tips: str
    safety_notes: str


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def pick(dataset: list[dict], target: str) -> dict | None:
    t = target.lower()
    exact = [e for e in dataset if e["name"].lower() == t]
    prefix = sorted((e for e in dataset if e["name"].lower().startswith(t)), key=lambda e: len(e["name"]))
    if exact or prefix:
        return (exact or prefix)[0]
    scored = [(difflib.SequenceMatcher(None, t, e["name"].lower()).ratio(), e) for e in dataset]
    score, best = max(scored, key=lambda x: x[0])
    return best if score >= 0.6 else None


def fill_sections(db, ex: dict, instructions: str) -> Fill:
    system = (
        "You write exercise-page sections for gym beginners. Base them on the exercise facts and source instructions given. "
        "Plain language, concise bullet points as text lines starting with '- '. Never encourage pushing through pain; "
        "include when to stop and seek a qualified trainer or clinician. "
        'Return JSON with string keys: "setup", "common_mistakes", "technique_tips", "safety_notes".'
    )
    user = (
        f"Exercise: {ex['name']}\nEquipment: {ex.get('equipment')}\n"
        f"Primary muscles: {', '.join(ex.get('primaryMuscles', []))}\n"
        f"Secondary muscles: {', '.join(ex.get('secondaryMuscles', []))}\n"
        f"Source instructions:\n{instructions}"
    )
    out = llm.chat(db, [{"role": "system", "content": system}, {"role": "user", "content": user}],
                   purpose="exercise_draft", json_mode=True, temperature=0.3)
    return Fill.model_validate_json(out)


def to_text(f: Fill) -> str:
    return "\n\n".join(f"{k}: {getattr(f, k)}" for k in SECTIONS)


def build_exercise(db, source: DataSource, ex: dict) -> Exercise:
    instructions = "\n".join(f"{i}. {s}" for i, s in enumerate(ex.get("instructions", []), 1))
    reference = (f"{ex['name']} | equipment: {ex.get('equipment')} | primary: {ex.get('primaryMuscles')} | "
                 f"secondary: {ex.get('secondaryMuscles')}\n{instructions}")

    feedback: list[str] = []
    report: dict = {}
    fill = None
    for attempt in (1, 2):
        fill = fill_sections(db, ex, instructions + ("\nFix: " + "; ".join(feedback) if feedback else ""))
        text = to_text(fill) + "\n\n" + instructions
        checks = content.check_text(text, max_grade=12)
        review = content.critic(db, kind="exercise page", draft=to_text(fill), reference=reference)
        feedback = checks["issues"] + review["issues"]
        report = {"attempt": attempt, "checks": checks, "critic": review,
                  "passed": not checks["issues"] and review["ok"]}
        if report["passed"]:
            break

    row = Exercise(
        slug=slugify(ex["name"]),
        name=ex["name"],
        category=ex.get("category") or "",
        equipment=ex.get("equipment") or "",
        primary_muscles=ex.get("primaryMuscles", []),
        secondary_muscles=ex.get("secondaryMuscles", []),
        setup=fill.setup,
        execution=instructions,
        common_mistakes=fill.common_mistakes,
        technique_tips=fill.technique_tips,
        safety_notes=fill.safety_notes,
        source_id=source.id,
        source_url=f"{SOURCE_PAGE}/tree/main/exercises/{ex['id']}",
        ai_filled_sections=SECTIONS if instructions else SECTIONS + ["execution"],
        check_report=report,
        review_status="draft",
    )
    for img in ex.get("images", []):
        url = f"{BASE}/exercises/{img}"
        if requests.head(url, timeout=20).status_code != 200:
            continue
        row.media.append(ExerciseMedia(
            url=url, media_type="image", source_id=source.id,
            license="Unlicense (as stated by Free Exercise DB; image provenance unverified)",
            attribution=source.attribution_text,
        ))
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="only print how targets match the dataset")
    args = ap.parse_args()

    dataset = requests.get(DATA_URL, timeout=60).json()
    chosen: list[dict] = []
    for t in TARGETS:
        m = pick(dataset, t)
        if not m or m in chosen:
            print(f"! no unique match for {t!r}")
            continue
        chosen.append(m)
        print(f"{t!r} -> {m['name']!r} ({m.get('equipment')}, {m.get('level')})")
    if args.dry_run:
        return

    init_db()
    with SessionLocal() as db:
        source = db.scalar(select(DataSource).where(DataSource.name == SOURCE_NAME))
        if not source or source.status != "approved":
            sys.exit(f"Source '{SOURCE_NAME}' is not approved. Run seed_sources.py first.")
        for ex in chosen:
            if db.scalar(select(Exercise).where(Exercise.slug == slugify(ex["name"]))):
                print(f"= {ex['name']} exists")
                continue
            try:
                row = build_exercise(db, source, ex)
                db.add(row)
                db.commit()
            except llm.RateLimitExceeded:
                sys.exit("Rate limited")
            except Exception as e:
                db.rollback()
                print(f"! {ex['name']} failed: {e}")
                continue
            r = row.check_report
            print(f"+ {row.name}: {len(row.media)} media, checks {'passed' if r['passed'] else 'FLAGGED'}")


if __name__ == "__main__":
    main()
