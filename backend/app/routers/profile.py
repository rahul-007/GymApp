from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ConsentRecord, User, UserProfile, utcnow
from ..schemas import ProfileIn, ProfileOut
from ..security import get_current_user

router = APIRouter(prefix="/profile", tags=["profile"])

CONSENT_VERSION = "2026-11"


@router.get("", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.get(UserProfile, user.id)
    if not profile:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not set up yet")
    return profile


@router.put("", response_model=ProfileOut)
def save_profile(body: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.get(UserProfile, user.id)
    if not profile:
        profile = UserProfile(user_id=user.id, consented_at=utcnow(), consent_version=CONSENT_VERSION)
        db.add(profile)
    if profile.consent_version != CONSENT_VERSION:
        profile.consent_version, profile.consented_at = CONSENT_VERSION, utcnow()
    if not db.scalar(select(ConsentRecord.id).where(ConsentRecord.user_id == user.id, ConsentRecord.version == CONSENT_VERSION)):
        db.add(ConsentRecord(user_id=user.id, version=CONSENT_VERSION))
    profile.experience_level = body.experience_level
    profile.goal = body.goal
    profile.diet_preference = body.diet_preference
    profile.units = body.units
    db.commit()
    return profile
