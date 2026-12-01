from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ProblemReport, User
from ..schemas import ReportIn
from ..security import RateLimit, get_current_user

router = APIRouter(prefix="/reports", tags=["reports"])
report_limit = RateLimit(attempts=5, seconds=60)


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(report_limit)])
def create_report(body: ReportIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(ProblemReport(user_id=user.id, category=body.category, context=body.context.strip(), message=body.message.strip()))
    db.commit()
