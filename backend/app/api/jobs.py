from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.database import get_db
from app.models.entities import User, Job, UserJobAction
from app.schemas.api import JobCreate, JobDiscoveryRequest
from app.services.demo_jobs import seed_demo_jobs
from app.services.job_sources import discover_from_sources
from app.services.discovery_runner import perform_user_search

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("")
def create_job(data: JobCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Manual ingestion endpoint; future source adapters can use the same Job model.
    if data.source_job_id:
        existing = db.query(Job).filter(
            Job.source == data.source,
            Job.source_job_id == data.source_job_id,
        ).first()
        if existing:
            return {"id": existing.id, "duplicate": True}
    job = Job(**data.model_dump())
    db.add(job)
    db.commit()
    db.refresh(job)
    return {"id": job.id, "duplicate": False}


@router.post("/discover")
def discover_jobs(
    data: JobDiscoveryRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Discover jobs, persist them, and apply this user's saved preferences."""
    # The current runner supports the two configured public feeds. Keep the
    # request schema for forward compatibility and validate source names.
    unsupported = set(data.sources) - {"remoteok", "arbeitnow"}
    if unsupported:
        raise HTTPException(422, f"Unsupported sources: {', '.join(sorted(unsupported))}")
    try:
        return perform_user_search(db, user.id, "manual")
    except Exception as exc:
        raise HTTPException(502, f"Job discovery failed: {str(exc)[:300]}") from exc


@router.post("/seed-demo")
def seed_demo_job_records(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Load clearly labelled fictional listings to test the matching workflow."""
    return seed_demo_jobs(db)


@router.get("/shortlisted")
def list_shortlisted_jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Job, UserJobAction).join(
        UserJobAction, UserJobAction.job_id == Job.id
    ).filter(UserJobAction.user_id == user.id, UserJobAction.is_shortlisted.is_(True),
             UserJobAction.is_dismissed.is_(False), Job.status == "active").order_by(UserJobAction.updated_at.desc()).all()
    return [{k: v for k, v in job.__dict__.items() if not k.startswith("_")} | {"is_shortlisted": True} for job, _ in rows]


@router.post("/{job_id}/shortlist")
def toggle_shortlist(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id, Job.status == "active").first()
    if not job: raise HTTPException(404, "Job not found")
    action = db.query(UserJobAction).filter_by(user_id=user.id, job_id=job_id).first()
    if not action:
        action = UserJobAction(user_id=user.id, job_id=job_id, is_shortlisted=True)
        db.add(action)
    else:
        action.is_shortlisted = not action.is_shortlisted
        if action.is_shortlisted: action.is_dismissed = False
    db.commit()
    return {"job_id": job_id, "is_shortlisted": action.is_shortlisted}


@router.post("/{job_id}/dismiss")
def dismiss_job(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id, Job.status == "active").first()
    if not job: raise HTTPException(404, "Job not found")
    action = db.query(UserJobAction).filter_by(user_id=user.id, job_id=job_id).first()
    if not action:
        action = UserJobAction(user_id=user.id, job_id=job_id, is_dismissed=True)
        db.add(action)
    else:
        action.is_dismissed = True
        action.is_shortlisted = False
    db.commit()
    return {"job_id": job_id, "is_dismissed": True}


@router.post("/{job_id}/restore")
def restore_job(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    action = db.query(UserJobAction).filter_by(user_id=user.id, job_id=job_id).first()
    if not action: raise HTTPException(404, "Dismissed job not found")
    action.is_dismissed = False
    db.commit()
    return {"job_id": job_id, "is_dismissed": False}


@router.get("")
def list_jobs(
    limit: int = 100,
    include_dismissed: bool = False,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Job).filter(Job.status == "active")
    actions = db.query(UserJobAction).filter(UserJobAction.user_id == user.id).all()
    action_map = {a.job_id: a for a in actions}
    if not include_dismissed:
        dismissed_ids = [a.job_id for a in actions if a.is_dismissed]
        if dismissed_ids: query = query.filter(~Job.id.in_(dismissed_ids))
    rows = query.order_by(Job.created_at.desc()).limit(min(max(limit, 1), 200)).all()
    return [{**{k:v for k,v in j.__dict__.items() if not k.startswith("_")},
             "is_shortlisted": bool(action_map.get(j.id) and action_map[j.id].is_shortlisted)} for j in rows]
