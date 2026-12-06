from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from app.api.deps import current_user
from app.core.database import get_db
from app.models.entities import User
from app.models.preferences import JobSearchPreference
from app.schemas.api import PreferencesUpdate
from app.services.preferences import DEFAULTS, next_run, preferences_dict

router = APIRouter(prefix="/preferences", tags=["preferences"])


def get_or_create(db, user_id):
    pref = db.query(JobSearchPreference).filter_by(user_id=user_id).first()
    if not pref:
        pref = JobSearchPreference(user_id=user_id, **DEFAULTS)
        pref.next_run_at = next_run(pref)
        db.add(pref); db.commit(); db.refresh(pref)
    return pref


@router.get("")
def get_preferences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return preferences_dict(get_or_create(db, user.id))


@router.put("")
def save_preferences(data: PreferencesUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try: ZoneInfo(data.timezone)
    except ZoneInfoNotFoundError: raise HTTPException(422, "Unknown timezone")
    if data.frequency not in {"daily", "weekly", "monthly"}: raise HTTPException(422, "Frequency must be daily, weekly or monthly")
    if not data.work_arrangements: raise HTTPException(422, "Select at least one work arrangement")
    pref = get_or_create(db, user.id)
    for key, value in data.model_dump().items(): setattr(pref, key, value)
    pref.next_run_at = next_run(pref)
    db.commit(); db.refresh(pref)
    return preferences_dict(pref)
