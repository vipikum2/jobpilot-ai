from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.database import get_db
from app.models.entities import User, Resume
from app.services.resume_parser import extract_pdf_text
from app.services.profile_service import build_profile

router = APIRouter(prefix="/resumes", tags=["resumes"])

@router.post("")
async def upload_resume(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    filename, text = await extract_pdf_text(file)
    profile = await build_profile(text)
    resume = Resume(user_id=user.id, filename=filename, extracted_text=text, profile=profile)
    db.add(resume); db.commit(); db.refresh(resume)
    return {"id": resume.id, "filename": resume.filename, "profile": resume.profile, "message": "Resume parsed and profile created"}

@router.get("")
def list_resumes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": r.id, "filename": r.filename, "profile": r.profile, "created_at": r.created_at} for r in db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.id.desc()).all()]
