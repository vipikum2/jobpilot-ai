from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.database import get_db
from app.models.entities import User, Resume, JobMatch, ApplicationDraft
from app.services.resume_parser import extract_pdf_text
from app.services.profile_service import build_profile
from app.api.matching import match_resume
from app.schemas.api import ProfileUpdate

router = APIRouter(prefix="/resumes", tags=["resumes"])

@router.post("")
async def upload_resume(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    filename, text = await extract_pdf_text(file)
    profile = await build_profile(text)
    resume = Resume(user_id=user.id, filename=filename, extracted_text=text, profile=profile)
    db.add(resume); db.commit(); db.refresh(resume)
    # The newest resume becomes the active profile: drop matches scored against older resumes
    # and score the stored job pool against the new profile so its matches appear immediately.
    db.query(JobMatch).filter(JobMatch.user_id == user.id).delete(synchronize_session=False)
    matches = match_resume(db, user, resume)
    return {
        "id": resume.id,
        "filename": resume.filename,
        "profile": resume.profile,
        "message": "Resume parsed and profile created",
        "matched": len(matches),
        "generation": resume.profile.get("generation") or {"mode": "unknown"},
    }

@router.get("")
def list_resumes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": r.id, "filename": r.filename, "profile": r.profile, "created_at": r.created_at, "generation": r.profile.get("generation") or {"mode": "unknown"}} for r in db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.id.desc()).all()]

LIST_PROFILE_FIELDS = ("skills", "domains", "roles", "locations", "achievements")

@router.patch("/{resume_id}/profile")
def update_profile(resume_id: int, body: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Save user edits to the extracted profile and re-score that resume's matches."""
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(404, "Resume not found")
    profile = dict(resume.profile or {})
    profile["headline"] = body.headline.strip()
    profile["seniority"] = (body.seniority or "").strip() or None
    profile["years_experience"] = body.years_experience
    profile["summary"] = body.summary.strip()
    for field in LIST_PROFILE_FIELDS:
        profile[field] = [item.strip() for item in getattr(body, field) if item.strip()]
    # Reassign the whole dict so SQLAlchemy detects the JSON change.
    resume.profile = profile
    db.commit(); db.refresh(resume)
    matches = match_resume(db, user, resume)
    return {"id": resume.id, "profile": resume.profile, "matched": len(matches), "message": "Profile saved and matches refreshed"}

@router.delete("/{resume_id}")
def delete_resume(resume_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(404, "Resume not found")
    # Rows referencing the resume would otherwise be orphaned where FK cascades are not enforced.
    db.query(JobMatch).filter(JobMatch.resume_id == resume.id, JobMatch.user_id == user.id).delete(synchronize_session=False)
    db.query(ApplicationDraft).filter(ApplicationDraft.resume_id == resume.id, ApplicationDraft.user_id == user.id).delete(synchronize_session=False)
    db.delete(resume)
    db.commit()
    return {"id": resume_id, "deleted": True, "message": "Resume and its match scores and application drafts were deleted"}