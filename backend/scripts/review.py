"""Human review and publishing (B4, B10, B11, B15).

  python backend/scripts/review.py list [library|exercises]
  python backend/scripts/review.py show library|exercise SLUG
  python backend/scripts/review.py approve library|exercise SLUG --by "Reviewer Name"
  python backend/scripts/review.py approve-source "USDA FoodData Central" --license "CC0 1.0"
  python backend/scripts/review.py verify-foods [--n 10]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, func, select  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.models import DataSource, Exercise, Food, LibraryChunk, LibraryTopic, utcnow  # noqa: E402
from app.services.content import chunk_text  # noqa: E402
from app.services.embeddings import embed  # noqa: E402


def cmd_list(db, args):
    if args.kind in (None, "library"):
        for t in db.scalars(select(LibraryTopic).order_by(LibraryTopic.slug)):
            ok = t.check_report.get("passed")
            print(f"library   {t.slug:35} {t.review_status:9} checks={'ok' if ok else 'FLAGGED'}")
    if args.kind in (None, "exercises"):
        for e in db.scalars(select(Exercise).order_by(Exercise.slug)):
            ok = e.check_report.get("passed")
            print(f"exercise  {e.slug:35} {e.review_status:9} checks={'ok' if ok else 'FLAGGED'} media={len(e.media)}")


def cmd_show(db, args):
    if args.kind == "library":
        t = db.scalar(select(LibraryTopic).where(LibraryTopic.slug == args.slug))
        if not t:
            sys.exit("Not found")
        print(f"# {t.title}\n\n{t.body}\n\nSources: {json.dumps(t.source_refs, indent=2)}")
        print(f"\nReport: {json.dumps(t.check_report, indent=2)}")
    else:
        e = db.scalar(select(Exercise).where(Exercise.slug == args.slug))
        if not e:
            sys.exit("Not found")
        print(f"# {e.name}  [{e.equipment}]\nPrimary: {e.primary_muscles}  Secondary: {e.secondary_muscles}")
        for f in ("setup", "execution", "common_mistakes", "technique_tips", "safety_notes"):
            print(f"\n## {f}{' (AI draft)' if f in e.ai_filled_sections else ''}\n{getattr(e, f)}")
        for m in e.media:
            print(f"\nmedia: {m.url}  [{m.license}]")
        print(f"\nReport: {json.dumps(e.check_report, indent=2)}")


def cmd_approve(db, args):
    now = utcnow()
    if args.kind == "library":
        t = db.scalar(select(LibraryTopic).where(LibraryTopic.slug == args.slug))
        if not t:
            sys.exit("Not found")
        chunks = chunk_text(t.body)
        db.execute(delete(LibraryChunk).where(LibraryChunk.topic_id == t.id))
        for text, vec in zip(chunks, embed([f"{t.title}\n\n{c}" for c in chunks])):
            db.add(LibraryChunk(topic_id=t.id, content=text, embedding=vec))
        t.review_status, t.reviewed_by, t.reviewed_at = "approved", args.by, now
        print(f"Published {t.slug} with {len(chunks)} embedded chunks")
    else:
        e = db.scalar(select(Exercise).where(Exercise.slug == args.slug))
        if not e:
            sys.exit("Not found")
        e.review_status, e.reviewed_by, e.reviewed_at = "approved", args.by, now
        print(f"Published {e.slug}")
    db.commit()


def cmd_approve_source(db, args):
    s = db.scalar(select(DataSource).where(DataSource.name == args.name))
    if not s:
        sys.exit("Unknown source")
    s.status, s.license = "approved", args.license
    s.notes += f"\nApproved manually on {utcnow():%Y-%m-%d} after licence check."
    db.commit()
    print(f"Approved {s.name} ({s.license})")


def cmd_verify_foods(db, args):
    """Random sample; flags rows whose energy disagrees with 4P+4C+9F by more than 25%."""
    bad = 0
    for f in db.scalars(select(Food).order_by(func.random()).limit(args.n)):
        est = 4 * f.protein_g + 4 * f.carbs_g + 9 * f.fat_g
        off = abs(est - f.energy_kcal) / max(f.energy_kcal, 1)
        flag = "CHECK" if off > 0.25 and f.energy_kcal > 20 else "ok"
        bad += flag == "CHECK"
        print(f"{flag:5} {f.name[:60]:60} kcal={f.energy_kcal:6.1f} P={f.protein_g} C={f.carbs_g} F={f.fat_g}  {f.source_url}")
    print(f"\n{bad} of {args.n} flagged. Open the URLs to compare against the source.")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list"); p.add_argument("kind", nargs="?", choices=["library", "exercises"]); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("show"); p.add_argument("kind", choices=["library", "exercise"]); p.add_argument("slug"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("approve"); p.add_argument("kind", choices=["library", "exercise"]); p.add_argument("slug")
    p.add_argument("--by", required=True); p.set_defaults(fn=cmd_approve)
    p = sub.add_parser("approve-source"); p.add_argument("name"); p.add_argument("--license", required=True); p.set_defaults(fn=cmd_approve_source)
    p = sub.add_parser("verify-foods"); p.add_argument("--n", type=int, default=10); p.set_defaults(fn=cmd_verify_foods)
    args = ap.parse_args()
    with SessionLocal() as db:
        args.fn(db, args)


if __name__ == "__main__":
    main()
