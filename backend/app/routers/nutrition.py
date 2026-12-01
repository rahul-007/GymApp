import base64
import datetime as dt
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import DataSource, Food, Meal, MealItem, User
from ..schemas import (
    DayOut, DayTotal, FoodMatchOut, ItemPatch, MealIn, MealItemOut, MealOut, Nutrients,
    ParseIn, ParseOut, ProposedItem, WebSourceOut,
)
from ..security import get_current_user
from ..services import llm, nutrition

log = logging.getLogger(__name__)
router = APIRouter(prefix="/nutrition", tags=["nutrition"])

MANUAL_LABEL = "Entered by you (not from a verified database)"
AI_LABEL = "AI estimate, not from a verified database"


def _match_out(db: Session, f: Food) -> FoodMatchOut:
    src = db.get(DataSource, f.source_id)
    return FoodMatchOut(
        food_id=f.id, name=f.name, source_name=src.name if src else "",
        energy_kcal=f.energy_kcal, protein_g=f.protein_g, carbs_g=f.carbs_g, fat_g=f.fat_g, fibre_g=f.fibre_g,
    )


def _item_out(i: MealItem) -> MealItemOut:
    return MealItemOut(
        id=i.id, food_id=i.food_id, name=i.name, grams=i.quantity_g, source_label=i.source_label,
        is_ai_estimate=i.is_ai_estimate, nutrients=Nutrients(**{f: getattr(i, f) for f in nutrition.NUTRIENT_FIELDS}),
    )


def _meal_out(m: Meal) -> MealOut:
    return MealOut(
        id=m.id, meal_type=m.meal_type, eaten_at=m.eaten_at, items=[_item_out(i) for i in m.items],
        totals=Nutrients(**nutrition.totals(m.items)),
    )


def _own_item(db: Session, user: User, item_id: int) -> MealItem:
    item = db.get(MealItem, item_id)
    if not item or item.meal.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Entry not found")
    return item


def _day_bounds(day: dt.date) -> tuple[dt.datetime, dt.datetime]:
    start = dt.datetime.combine(day, dt.time.min, tzinfo=dt.timezone.utc)
    return start, start + dt.timedelta(days=1)


@router.post("/parse", response_model=ParseOut)
def parse(body: ParseIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    image = None
    if body.image_base64:
        try:
            base64.b64decode(body.image_base64, validate=True)
        except ValueError:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "That image could not be read.")
        image = (body.image_mime, body.image_base64)
    try:
        parsed = nutrition.parse_meal(db, body.text, user.id, image)
    except llm.RateLimitExceeded:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Please wait a moment.")
    except llm.LLMNotConfigured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Food parsing is not available right now.")
    except Exception:
        log.exception("meal parse failed", extra={"extra_fields": {"has_image": image is not None}})
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Could not read your meal right now. Please try again.")
    # Macros come from the LLM plus Tavily web search, not from the food database.
    try:
        estimates = nutrition.estimate_nutrition(db, [p.name for p in parsed], user.id)
    except Exception:
        log.exception("nutrition estimate failed", extra={"extra_fields": {"item_count": len(parsed)}})
        estimates = {}  # the screen falls back to manual entry
    items = []
    for p in parsed:
        grams, basis = nutrition.resolve_grams(db, None, p)
        est = estimates.get(p.name.lower())
        question = None
        if est is None:
            question = f"We could not find nutrition for '{p.name}'. Enter the values yourself."
        elif basis == "unknown":
            question = f"How much {p.name} did you have? Enter the amount in grams."
        elif basis == "estimated":
            question = f"We guessed the amount of {p.name}. Please check it."
        items.append(ProposedItem(
            name=p.name, quantity=p.quantity, unit=p.unit, grams=grams, basis=basis, match_how="none",
            match=None, alternatives=[], ai_estimate=est.nutrients if est else None,
            summary=est.summary if est else None,
            sources=[WebSourceOut(title=s.title, url=s.url) for s in est.sources] if est else [],
            question=question,
        ))
    return ParseOut(items=items)


@router.get("/foods", response_model=list[FoodMatchOut])
def search_foods(q: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = q.strip()[:100]
    if len(q) < 2:
        return []
    food, alts, _how = nutrition.match_food(db, q, limit=8)
    rows = ([food] if food else []) + alts
    by_name = db.scalars(select(Food).where(Food.name.ilike(f"%{q}%")).order_by(Food.name).limit(10)).all()
    seen, out = set(), []
    for f in rows + list(by_name):
        if f.id not in seen:
            seen.add(f.id)
            out.append(_match_out(db, f))
    return out[:12]


@router.post("/meals", response_model=MealOut, status_code=status.HTTP_201_CREATED)
def create_meal(body: MealIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    day = body.date or dt.datetime.now(dt.timezone.utc).date()
    meal = Meal(user_id=user.id, meal_type=body.meal_type, eaten_at=dt.datetime.combine(day, dt.time(12), tzinfo=dt.timezone.utc))
    for it in body.items:
        if it.nutrients:
            # Portion totals are stored as given. food_id is dropped so later amount edits never overwrite them.
            values = {f: round(getattr(it.nutrients, f), 1) for f in nutrition.NUTRIENT_FIELDS}
            label, name = (AI_LABEL if it.ai_estimate else MANUAL_LABEL), it.name
            meal.items.append(MealItem(
                name=name, quantity_g=it.grams, source_label=label, is_ai_estimate=it.ai_estimate, **values,
            ))
            continue
        if it.food_id is not None:
            food = db.get(Food, it.food_id)
            if not food:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown food")
            src = db.get(DataSource, food.source_id)
            values, label, name = nutrition.calc(food, it.grams), src.name if src else "", food.name
        elif it.manual:
            per100 = it.manual
            values = {f: round(getattr(per100, f) * it.grams / 100, 1) for f in nutrition.NUTRIENT_FIELDS}
            label, name = (AI_LABEL if it.ai_estimate else MANUAL_LABEL), it.name
        else:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Each item needs a food or manual values")
        meal.items.append(MealItem(
            food_id=it.food_id, name=name, quantity_g=it.grams, source_label=label,
            is_ai_estimate=it.ai_estimate and it.food_id is None, **values,
        ))
    db.add(meal)
    db.commit()
    return _meal_out(meal)


@router.get("/days/{day}", response_model=DayOut)
def get_day(day: dt.date, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start, end = _day_bounds(day)
    meals = db.scalars(
        select(Meal).options(selectinload(Meal.items))
        .where(Meal.user_id == user.id, Meal.eaten_at >= start, Meal.eaten_at < end).order_by(Meal.id)
    ).all()
    all_items = [i for m in meals for i in m.items]
    return DayOut(date=day, meals=[_meal_out(m) for m in meals], totals=Nutrients(**nutrition.totals(all_items)))


@router.get("/history", response_model=list[DayTotal])
def history(days: int = 14, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    days = max(1, min(days, 90))
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    meals = db.scalars(
        select(Meal).options(selectinload(Meal.items)).where(Meal.user_id == user.id, Meal.eaten_at >= since)
    ).all()
    by_day: dict[dt.date, list[Meal]] = {}
    for m in meals:
        by_day.setdefault(m.eaten_at.date(), []).append(m)
    return [
        DayTotal(date=d, meals=len(ms), totals=Nutrients(**nutrition.totals([i for m in ms for i in m.items])))
        for d, ms in sorted(by_day.items(), reverse=True)
    ]


@router.get("/recent", response_model=list[MealItemOut])
def recent(limit: int = 5, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(MealItem).join(Meal).where(Meal.user_id == user.id).order_by(MealItem.id.desc()).limit(max(1, min(limit, 20)))
    ).all()
    return [_item_out(i) for i in rows]


@router.patch("/items/{item_id}", response_model=MealItemOut)
def edit_item(item_id: int, body: ItemPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = _own_item(db, user, item_id)
    grams = body.grams or item.quantity_g
    if body.nutrients:
        values = {f: round(getattr(body.nutrients, f), 1) for f in nutrition.NUTRIENT_FIELDS}
        item.food_id, item.is_ai_estimate, item.source_label = None, False, MANUAL_LABEL
    else:
        food = db.get(Food, item.food_id) if item.food_id else None
        if food:
            values = nutrition.calc(food, grams)
        else:
            ratio = grams / item.quantity_g
            values = {f: round(getattr(item, f) * ratio, 1) for f in nutrition.NUTRIENT_FIELDS}
    item.quantity_g = grams
    for f, v in values.items():
        setattr(item, f, v)
    db.commit()
    return _item_out(item)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = _own_item(db, user, item_id)
    meal = item.meal
    db.delete(item)
    db.flush()
    if not db.scalars(select(MealItem).where(MealItem.meal_id == meal.id)).first():
        db.delete(meal)
    db.commit()
