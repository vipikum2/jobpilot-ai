from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.database import get_db
from app.models.entities import User
from app.models.preferences import SearchRun
from app.models.preferences import JobSearchPreference
from app.services.preferences import preferences_dict

router = APIRouter(prefix="/activity", tags=["search activity"])

@router.get("")
def search_activity(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(SearchRun).filter_by(user_id=user.id).order_by(SearchRun.started_at.desc()).limit(100).all()
    return [{"id": r.id, "trigger": r.trigger, "status": r.status, "inserted": r.inserted, "updated": r.updated, "unchanged": r.unchanged, "matched": r.matched, "summary": r.summary, "started_at": r.started_at, "finished_at": r.finished_at} for r in rows]

@router.get("/schedule")
def schedule_status(user: User = Depends(current_user), db: Session = Depends(get_db)):
    pref = db.query(JobSearchPreference).filter_by(user_id=user.id).first()
    return preferences_dict(pref) if pref else {"search_enabled": False, "next_run_at": None, "last_run_at": None}
