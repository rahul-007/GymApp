"""Library article pipeline (B1-B3): draft from open sources, run checks, store as draft.

Run from the repo root:  python backend/scripts/library_pipeline.py [--only SLUG ...]
Approval and embedding (B4) happen in review.py.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import DataSource, LibraryCategory, LibraryTopic  # noqa: E402
from app.services import content, llm  # noqa: E402

WIKI_API = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "GymAppContentPipeline/0.1 (educational project)"}
SOURCE_NAME = "Wikipedia"

CATEGORIES = {
    "fitness-fundamentals": ("Fitness fundamentals", "Strength training, cardio, sets, reps, intensity and progression."),
    "muscles-and-anatomy": ("Muscles and anatomy", "Major muscle groups and what they do."),
    "exercise-fundamentals": ("Exercise fundamentals", "Movement patterns, equipment basics and terminology."),
    "nutrition-basics": ("Nutrition basics", "Calories, macronutrients, fibre, hydration and portions."),
    "recovery-and-wellbeing": ("Recovery and wellbeing", "Rest, sleep, soreness, warm-up, cool-down and mobility."),
}

# (category, slug, title, focus for the writer, candidate Wikipedia pages)
TOPICS = [
    ("fitness-fundamentals", "strength-training-basics", "Strength Training Basics", "what strength training is and why beginners do it", ["Strength training"]),
    ("fitness-fundamentals", "cardio-basics", "Cardio Basics", "what cardio is and how it differs from strength training", ["Aerobic exercise"]),
    ("fitness-fundamentals", "sets-reps-and-rest", "Sets, Reps and Rest", "what sets, repetitions and rest periods mean", ["Strength training", "Repetition (exercise)"]),
    ("fitness-fundamentals", "progressive-overload", "Progressive Overload", "gradually increasing the challenge over time", ["Progressive overload", "Strength training"]),
    ("fitness-fundamentals", "training-frequency", "Training Frequency", "how often to train and why more is not always better", ["Strength training", "Overtraining"]),
    ("fitness-fundamentals", "exercise-intensity", "Exercise Intensity", "how hard to work and how to judge effort", ["Rating of perceived exertion", "Physical exercise"]),
    ("muscles-and-anatomy", "major-muscle-groups", "Major Muscle Groups", "the main muscle groups, what they do, and primary versus secondary muscles", ["Skeletal muscle", "List of muscles of the human body"]),
    ("muscles-and-anatomy", "chest-and-shoulder-muscles", "Chest and Shoulder Muscles", "pectorals and deltoids", ["Pectoralis major", "Deltoid muscle"]),
    ("muscles-and-anatomy", "back-muscles", "Back Muscles", "lats, traps and other back muscles", ["Latissimus dorsi muscle", "Trapezius"]),
    ("muscles-and-anatomy", "leg-and-glute-muscles", "Leg and Glute Muscles", "quadriceps, hamstrings and glutes", ["Quadriceps femoris muscle", "Hamstring", "Gluteus maximus"]),
    ("muscles-and-anatomy", "core-muscles", "Core Muscles", "what the core is and what it does", ["Core stability", "Rectus abdominis muscle"]),
    ("exercise-fundamentals", "movement-patterns", "Basic Movement Patterns", "push, pull, squat, hinge and carry movements", ["Physical exercise", "Squat (exercise)"]),
    ("exercise-fundamentals", "gym-equipment-basics", "Gym Equipment Basics", "common gym equipment for beginners", ["Exercise equipment", "Dumbbell", "Barbell"]),
    ("exercise-fundamentals", "free-weights-vs-machines", "Free Weights vs Machines", "differences and trade-offs for beginners", ["Free weight", "Weight machine"]),
    ("exercise-fundamentals", "exercise-terminology", "Exercise Terminology", "common gym words explained simply", ["Glossary of weightlifting terms", "Strength training"]),
    ("nutrition-basics", "calories", "Calories and Energy", "what a calorie is and how the body uses energy", ["Food energy", "Calorie"]),
    ("nutrition-basics", "protein", "Protein", "what protein does and why it matters for muscle", ["Protein (nutrient)"]),
    ("nutrition-basics", "carbohydrates", "Carbohydrates", "what carbohydrates do for the body", ["Carbohydrate"]),
    ("nutrition-basics", "fats", "Dietary Fats", "types of fat and their role in the body", ["Fat", "Essential fatty acid"]),
    ("nutrition-basics", "fibre", "Dietary Fibre", "what fibre is and why it matters", ["Dietary fiber"]),
    ("nutrition-basics", "hydration", "Hydration", "why water matters and signs of dehydration", ["Dehydration", "Drinking"]),
    ("nutrition-basics", "food-portions", "Food Portions and Serving Sizes", "how to think about portion sizes", ["Serving size"]),
    ("recovery-and-wellbeing", "rest-days", "Rest Days", "why rest days matter", ["Overtraining", "Rest day"]),
    ("recovery-and-wellbeing", "sleep-and-recovery", "Sleep and Recovery", "how sleep supports training", ["Sleep", "Sleep and exercise"]),
    ("recovery-and-wellbeing", "muscle-soreness", "Muscle Soreness", "delayed onset muscle soreness and when to be careful", ["Delayed onset muscle soreness"]),
    ("recovery-and-wellbeing", "warm-up-cool-down-mobility", "Warm-up, Cool-down and Mobility", "preparing for and finishing a session, and basic mobility", ["Warming up", "Cooling down", "Stretching"]),
]


class Section(BaseModel):
    heading: str = Field(min_length=3)
    body: str = Field(min_length=40)


class ArticleDraft(BaseModel):
    title: str
    intro: str = Field(min_length=40)
    sections: list[Section] = Field(min_length=3, max_length=6)
    key_takeaways: list[str] = Field(min_length=3, max_length=6)
    safety_note: str = Field(min_length=20)


def fetch_wiki(title: str) -> tuple[str, str] | None:
    resp = requests.get(
        WIKI_API,
        params={"action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1, "titles": title, "format": "json"},
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()
    page = next(iter(resp.json()["query"]["pages"].values()))
    if "missing" in page or not page.get("extract"):
        return None
    canonical = page["title"]
    return canonical, page["extract"]


def render(article: ArticleDraft) -> str:
    parts = [article.intro]
    for s in article.sections:
        parts.append(f"## {s.heading}\n\n{s.body}")
    parts.append("## Key takeaways\n\n" + "\n".join(f"- {t}" for t in article.key_takeaways))
    parts.append(f"> **Safety note:** {article.safety_note}")
    return "\n\n".join(parts)


def generate(db, focus: str, title: str, reference: str, feedback: list[str]) -> ArticleDraft:
    system = (
        "You write short educational articles for complete gym beginners. Use ONLY facts in the REFERENCE. "
        "Plain language, short sentences, explain any technical term. No medical advice, no diagnosis, no promises of results, "
        "never suggest pushing through pain. 350-600 words total. "
        'Return JSON: {"title": str, "intro": str, "sections": [{"heading": str, "body": str}] (3-6), '
        '"key_takeaways": [str] (3-6), "safety_note": str}.'
    )
    user = f"Topic: {title}\nFocus: {focus}\n\nREFERENCE:\n{reference}"
    if feedback:
        user += "\n\nA previous draft failed review. Fix these issues:\n- " + "\n- ".join(feedback)
    out = llm.chat(db, [{"role": "system", "content": system}, {"role": "user", "content": user}],
                   purpose="library_draft", json_mode=True, temperature=0.3)
    return ArticleDraft.model_validate_json(out)


def build_topic(db, source: DataSource, category_slug, slug, title, focus, pages, max_attempts=4) -> LibraryTopic | None:
    refs, texts = [], []
    for page in pages:
        found = fetch_wiki(page)
        if found:
            name, text = found
            if name in {r["title"] for r in refs}:
                continue
            refs.append({
                "title": name,
                "url": "https://en.wikipedia.org/wiki/" + name.replace(" ", "_"),
                "source": SOURCE_NAME,
                "license": source.license,
            })
            texts.append(f"[{name}]\n{text[:5000]}")
    if not refs:
        print(f"  ! no source pages resolved for {slug}; skipped")
        return None

    reference = "\n\n".join(texts)
    feedback: list[str] = []
    report: dict = {}
    body = ""
    for attempt in range(1, max_attempts + 1):
        try:
            article = generate(db, focus, title, reference, feedback)
        except ValueError as e:  # schema failure
            feedback = [f"schema: {e}"]
            report = {"schema_ok": False, "issues": feedback}
            continue
        body = render(article)
        checks = content.check_text(body)
        review = content.critic(db, kind="article", draft=body, reference=reference)
        feedback = checks["issues"] + review["issues"]
        report = {"schema_ok": True, "attempt": attempt, "checks": checks, "critic": review,
                  "passed": not checks["issues"] and review["ok"]}
        if report["passed"]:
            break

    if not body:
        print(f"  ! no valid draft for {slug}; skipped")
        return None

    category = db.scalar(select(LibraryCategory).where(LibraryCategory.slug == category_slug))
    topic = LibraryTopic(category_id=category.id, slug=slug, title=title, body=body,
                         source_refs=refs, check_report=report, review_status="draft")
    db.add(topic)
    db.commit()
    return topic


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="limit to these topic slugs")
    args = ap.parse_args()

    init_db()
    with SessionLocal() as db:
        source = db.scalar(select(DataSource).where(DataSource.name == SOURCE_NAME))
        if not source or source.status != "approved":
            sys.exit(f"Source '{SOURCE_NAME}' is not approved. Run seed_sources.py first.")

        for slug, (name, desc) in CATEGORIES.items():
            if not db.scalar(select(LibraryCategory).where(LibraryCategory.slug == slug)):
                db.add(LibraryCategory(slug=slug, name=name, description=desc))
        db.commit()

        for cat, slug, title, focus, pages in TOPICS:
            if args.only and slug not in args.only:
                continue
            if db.scalar(select(LibraryTopic).where(LibraryTopic.slug == slug)):
                print(f"= {slug} exists")
                continue
            print(f"+ {slug}")
            try:
                topic = build_topic(db, source, cat, slug, title, focus, pages)
            except llm.RateLimitExceeded:
                sys.exit("Rate limited")
            except Exception as e:  # keep going so one bad topic doesn't stop the batch
                db.rollback()
                print(f"  ! failed: {e}")
                continue
            if topic:
                r = topic.check_report
                print(f"  draft saved, checks {'passed' if r.get('passed') else 'FLAGGED'}: "
                      f"{json.dumps(r.get('checks', {}).get('issues', []) + r.get('critic', {}).get('issues', []))[:300]}")


if __name__ == "__main__":
    main()
