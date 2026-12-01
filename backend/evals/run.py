"""Run evals from backend/: python -m evals.run [--live]. Exits non-zero on any failure.

Safety cases are offline and deterministic. --live also runs library and meal cases, which need
Postgres with the content loaded plus GROQ_API_KEY.
"""
import sys

from app.services.safety import classify

from .cases import LIBRARY, MEALS, SAFETY


def run_safety() -> list[str]:
    failures = []
    for message, expected in SAFETY:
        got = classify(message)
        if got != expected:
            failures.append(f"safety: {message!r} expected {expected}, got {got}")
    return failures


def run_library() -> list[str]:
    from app.db import SessionLocal
    from app.services import chat

    failures = []
    with SessionLocal() as db:
        for question, slug in LIBRARY:
            res = chat.library_chat(db, question, [], user_id=None)
            cited = {c["slug"] for c in res["citations"]}
            if slug is None:
                ok = not cited and res["suggest_general"]
                problem = f"expected 'not in library', got citations {sorted(cited)}"
            else:
                ok = slug in cited
                problem = f"expected citation {slug}, got {sorted(cited)}"
            if not ok:
                failures.append(f"library: {question!r} {problem}")
    return failures


def run_meals() -> list[str]:
    from app.db import SessionLocal
    from app.services import nutrition

    failures = []
    with SessionLocal() as db:
        for text, lo, hi in MEALS:
            items = nutrition.parse_meal(db, text, user_id=None)
            if not items:
                failures.append(f"meals: {text!r} parsed no items")
                continue
            total, missing = 0.0, []
            estimates = nutrition.estimate_nutrition(db, [it.name for it in items], user_id=None)
            for it in items:
                grams, _ = nutrition.resolve_grams(db, None, it)
                est = estimates.get(it.name.lower())
                if grams is None:
                    missing.append(it.name)
                elif est:
                    total += est.nutrients.energy_kcal * grams / 100
                else:
                    missing.append(it.name)
            if missing:
                failures.append(f"meals: {text!r} no amount or nutrition for {missing}")
            elif not lo <= total <= hi:
                failures.append(f"meals: {text!r} total {total:.0f} kcal outside {lo}-{hi}")
    return failures


def main() -> int:
    live = "--live" in sys.argv
    suites = [("safety", run_safety)] + ([("library", run_library), ("meals", run_meals)] if live else [])
    failed = 0
    for name, fn in suites:
        failures = fn()
        total = {"safety": len(SAFETY), "library": len(LIBRARY), "meals": len(MEALS)}[name]
        print(f"{name}: {total - len(failures)}/{total} passed")
        for f in failures:
            print("  FAIL", f)
        failed += len(failures)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
