from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ConsentRecord, LLMCallLog, Meal, MealItem, ProblemReport, User, UserProfile
from ..schemas import DeleteAccountIn
from ..security import auth_limit, get_current_user, verify_password

router = APIRouter(prefix="/account", tags=["account"])


@router.post("/delete", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(auth_limit)])
def delete_account(body: DeleteAccountIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Permanently removes the user and everything stored about them. The password guards against a stolen session."""
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Incorrect password")
    meal_ids = list(db.scalars(select(Meal.id).where(Meal.user_id == user.id)))
    if meal_ids:
        db.execute(delete(MealItem).where(MealItem.meal_id.in_(meal_ids)))
        db.execute(delete(Meal).where(Meal.id.in_(meal_ids)))
    db.execute(delete(LLMCallLog).where(LLMCallLog.user_id == user.id))
    db.execute(delete(ConsentRecord).where(ConsentRecord.user_id == user.id))
    db.execute(delete(ProblemReport).where(ProblemReport.user_id == user.id))
    db.execute(delete(UserProfile).where(UserProfile.user_id == user.id))
    db.execute(delete(User).where(User.id == user.id))
    db.commit()
