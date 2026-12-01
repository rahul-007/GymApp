from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import DataSource, Exercise, User
from ..schemas import ExerciseOut, ExerciseSummary, MediaOut
from ..security import get_current_user

router = APIRouter(prefix="/exercises", tags=["exercises"])

# Dataset muscle names grouped the way the PRD browses them.
MUSCLE_GROUPS = {
    "Chest": ["chest"],
    "Triceps": ["triceps"],
    "Back": ["lats", "middle back", "lower back", "traps"],
    "Biceps": ["biceps"],
    "Forearms": ["forearms"],
    "Shoulders": ["shoulders"],
    "Legs": ["quadriceps", "hamstrings", "calves", "adductors", "abductors"],
    "Glutes": ["glutes"],
    "Core": ["abdominals"],
}
PHASES = {"warmup", "main", "cooldown"}


def _summary(e: Exercise) -> ExerciseSummary:
    return ExerciseSummary(
        slug=e.slug, name=e.name, phase=e.phase, equipment=e.equipment, primary_muscles=e.primary_muscles,
        thumbnail=e.media[0].url if e.media else None,
    )


@router.get("/groups", response_model=list[str])
def groups(_: User = Depends(get_current_user)):
    return list(MUSCLE_GROUPS)


@router.get("", response_model=list[ExerciseSummary])
def search(q: str = "", group: str = "", phase: str = "", _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Exercise).options(selectinload(Exercise.media)).where(Exercise.review_status == "approved")
    if q.strip():
        stmt = stmt.where(Exercise.name.ilike(f"%{q.strip()[:100]}%"))
    if phase:
        if phase not in PHASES:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown phase")
        stmt = stmt.where(Exercise.phase == phase)
    if group:
        if group not in MUSCLE_GROUPS:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown muscle group")
        stmt = stmt.where(Exercise.primary_muscles.overlap(MUSCLE_GROUPS[group]))
    return [_summary(e) for e in db.scalars(stmt.order_by(Exercise.name))]


@router.get("/{slug}", response_model=ExerciseOut)
def detail(slug: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = db.scalar(
        select(Exercise).options(selectinload(Exercise.media)).where(Exercise.slug == slug, Exercise.review_status == "approved")
    )
    if not e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Exercise not found")
    source = db.get(DataSource, e.source_id) if e.source_id else None
    return ExerciseOut(
        slug=e.slug, name=e.name, category=e.category, phase=e.phase, equipment=e.equipment,
        primary_muscles=e.primary_muscles, secondary_muscles=e.secondary_muscles,
        setup=e.setup, execution=e.execution, common_mistakes=e.common_mistakes,
        technique_tips=e.technique_tips, safety_notes=e.safety_notes,
        ai_filled_sections=e.ai_filled_sections, source_name=source.name if source else None,
        source_url=e.source_url, reviewed_by=e.reviewed_by,
        media=[MediaOut(url=m.url, license=m.license, attribution=m.attribution) for m in e.media],
    )
