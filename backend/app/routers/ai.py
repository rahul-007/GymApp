import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from sqlalchemy import select

from ..db import get_db
from ..models import Exercise, User
from ..schemas import AnswerIn, AnswerOut, ChatIn, ChatOut, WebSource
from ..security import get_current_user
from ..services import chat as chat_service
from ..services import llm, nutrition, websearch
from ..services.safety import safety_check

log = logging.getLogger(__name__)
router = APIRouter(prefix="/ai", tags=["ai"])

LABEL = "AI-generated overview, not reviewed by our team. Educational only, not medical advice."
WEB_LABEL = ("Summarised by AI from web search results, not reviewed by our team. Check the sources below. "
             "Educational only, not medical advice.")


@router.post("/answer", response_model=AnswerOut)
def answer(body: AnswerIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Fallback for Learn and Exercises when the library has no matching content.

    Exercises try the model first, then web search with sources when the model does not know the topic.
    """
    if blocked := safety_check(body.query):
        return AnswerOut(text=blocked, label="Safety information")
    try:
        try:
            text = nutrition.ai_answer(db, body.kind, body.query, user.id)
        except nutrition.TopicUnknown:
            found = websearch.web_answer(db, body.query, user.id)
            if not found:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "We could not find reliable information about that exercise.")
            return AnswerOut(text=found["text"], label=WEB_LABEL, origin="web",
                             sources=[WebSource(title=r["title"], url=r["url"]) for r in found["sources"]])
    except llm.RateLimitExceeded:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Please wait a moment.")
    except llm.LLMNotConfigured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "This is not available right now.")
    except HTTPException:
        raise
    except Exception:
        log.exception("ai answer failed", extra={"extra_fields": {"kind": body.kind}})
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Could not generate an overview right now.")
    if not text:
        raise HTTPException(422, "We can only help with fitness, exercise and nutrition topics.")
    return AnswerOut(text=text, label=LABEL)


BADGES = {
    "library": "Library mode: answers come from reviewed articles",
    "general": "General mode: AI answer, not from the library and not reviewed",
    "exercise": "Exercise mode: based on this exercise page",
}


@router.post("/chat", response_model=ChatOut)
def chat(body: ChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    badge = BADGES[body.mode]
    blocked = safety_check(body.message) or next(
        (r for t in body.history if t.role == "user" and (r := safety_check(t.content))), None
    )
    if blocked:
        return ChatOut(text=blocked, mode=body.mode, badge=badge, citations=[], suggest_general=False, blocked=True)
    history = [t.model_dump() for t in body.history]
    try:
        if body.mode == "library":
            result = chat_service.library_chat(db, body.message, history, user.id)
        elif body.mode == "general":
            result = chat_service.general_chat(db, body.message, history, user.id)
        else:
            ex = db.scalar(select(Exercise).where(Exercise.slug == body.exercise_slug, Exercise.review_status == "approved"))
            if not ex:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "Exercise not found")
            result = chat_service.exercise_chat(db, ex, body.message, history, user.id)
    except llm.RateLimitExceeded:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Please wait a moment.")
    except llm.LLMNotConfigured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "This is not available right now.")
    except HTTPException:
        raise
    except Exception:
        log.exception("ai chat failed", extra={"extra_fields": {"mode": body.mode}})
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Could not answer right now.")
    return ChatOut(mode=body.mode, badge=badge, **result)
