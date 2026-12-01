import logging
import time
from datetime import timedelta

from groq import BadRequestError, Groq
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import LLMCallLog, utcnow

logger = logging.getLogger(__name__)


class RateLimitExceeded(Exception):
    pass


class LLMNotConfigured(Exception):
    pass


def chat(
    db: Session,
    messages: list[dict],
    *,
    purpose: str,
    user_id: int | None = None,
    vision: bool = False,
    json_mode: bool = False,
    temperature: float = 0.2,
) -> str:
    """Single entry point to Groq. Pass image parts in `messages` and set vision=True for multimodal calls."""
    return chat_message(
        db, messages, purpose=purpose, user_id=user_id, vision=vision, json_mode=json_mode, temperature=temperature,
    ).content


def chat_message(
    db: Session,
    messages: list[dict],
    *,
    purpose: str,
    user_id: int | None = None,
    vision: bool = False,
    json_mode: bool = False,
    temperature: float = 0.2,
    tools: list[dict] | None = None,
    tool_choice: str = "auto",
):
    """Like chat(), but returns the whole assistant message so callers can handle `tool_calls`."""
    if not settings.groq_api_key or not settings.ai_enabled:
        logger.warning("llm not configured", extra={"extra_fields": {"purpose": purpose, "ai_enabled": settings.ai_enabled}})
        raise LLMNotConfigured("AI features are disabled or GROQ_API_KEY is not set")

    if user_id is not None:
        since = utcnow() - timedelta(minutes=1)
        recent = db.scalar(
            select(func.count(LLMCallLog.id)).where(
                LLMCallLog.user_id == user_id, LLMCallLog.created_at >= since
            )
        )
        if recent >= settings.llm_rate_limit_per_minute:
            logger.warning("llm rate limit exceeded", extra={"extra_fields": {"user_id": user_id, "purpose": purpose}})
            raise RateLimitExceeded()

    model = settings.groq_vision_model if vision else settings.groq_text_model
    kwargs = {"response_format": {"type": "json_object"}} if json_mode else {}
    if tools:
        kwargs.update(tools=tools, tool_choice=tool_choice)
    started = time.monotonic()
    log = LLMCallLog(user_id=user_id, purpose=purpose, model=model)
    client = Groq(api_key=settings.groq_api_key, max_retries=4)  # SDK backs off on 429s
    try:
        for attempt in (1, 2):
            try:
                resp = client.chat.completions.create(
                    model=model, messages=messages, temperature=temperature, **kwargs
                )
                break
            except BadRequestError as e:
                # Groq sometimes returns malformed JSON in json_mode; one retry usually succeeds.
                if attempt == 2 or "json_validate_failed" not in str(e):
                    raise
    except Exception as e:
        log.success = False
        logger.error(
            "llm call failed",
            exc_info=True,
            extra={"extra_fields": {
                "purpose": purpose, "model": model, "user_id": user_id, "vision": vision,
                "error_type": type(e).__name__, "status_code": getattr(e, "status_code", None),
                "elapsed_ms": int((time.monotonic() - started) * 1000),
            }},
        )
        raise
    else:
        log.prompt_tokens = resp.usage.prompt_tokens
        log.completion_tokens = resp.usage.completion_tokens
        return resp.choices[0].message
    finally:
        log.latency_ms = int((time.monotonic() - started) * 1000)
        db.add(log)
        db.commit()
