from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import LibraryCategory, LibraryTopic, User
from ..schemas import CategoryOut, TopicOut, TopicSummary
from ..security import get_current_user

router = APIRouter(prefix="/library", tags=["library"])


@router.get("/categories", response_model=list[CategoryOut])
def categories(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    approved = db.scalars(select(LibraryTopic).where(LibraryTopic.review_status == "approved").order_by(LibraryTopic.id)).all()
    return [
        CategoryOut(
            slug=c.slug,
            name=c.name,
            description=c.description,
            topics=[TopicSummary(slug=t.slug, title=t.title) for t in approved if t.category_id == c.id],
        )
        for c in db.scalars(select(LibraryCategory).order_by(LibraryCategory.id))
    ]


@router.get("/topics/{slug}", response_model=TopicOut)
def topic(slug: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.scalar(select(LibraryTopic).where(LibraryTopic.slug == slug, LibraryTopic.review_status == "approved"))
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Topic not found")
    return TopicOut(
        slug=t.slug, title=t.title, body=t.body, category=t.category.name,
        source_refs=t.source_refs, reviewed_by=t.reviewed_by,
    )
