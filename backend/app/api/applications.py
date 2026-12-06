
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.database import get_db
from app.models.entities import User, Resume, Job, ApplicationDraft
from app.schemas.api import DraftRequest, DraftUpdate
from app.services.application_prep import prepare_application

router = APIRouter(prefix="/applications", tags=["application drafts"])


def draft_payload(draft: ApplicationDraft) -> dict:
    return {
        "id": draft.id,
        "job_id": draft.job_id,
        "resume_id": draft.resume_id,
        "status": draft.status,
        "tailored_summary": draft.tailored_summary,
        "cover_letter": draft.cover_letter,
        "tailored_resume": draft.tailored_resume,
        "application_checklist": draft.application_checklist or {},
        "generation": draft.generation or {
            "mode": "unknown",
            "provider": "unknown",
            "model": "unknown",
            "fallback_used": False,
            "fallback_reason": "Generation metadata is unavailable for this older draft.",
        },
        "job_title": draft.job.title if draft.job else "Unknown role",
        "company": draft.job.company if draft.job else "Unknown company",
        "job_url": draft.job.url if draft.job else None,
        "created_at": draft.created_at.isoformat() if draft.created_at else None,
    }


@router.post("/draft")
async def create_draft(
    data: DraftRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(
        Resume.id == data.resume_id,
        Resume.user_id == user.id,
    ).first()

    job = db.query(Job).filter(
        Job.id == data.job_id,
        Job.status == "active",
    ).first()

    if not resume or not job:
        raise HTTPException(404, "Resume or job not found")

    content = await prepare_application(
        resume.profile,
        resume.extracted_text,
        {
            "title": job.title,
            "company": job.company,
            "description": job.description,
        },
    )

    draft = ApplicationDraft(
        user_id=user.id,
        job_id=job.id,
        resume_id=resume.id,
        cover_letter=content.get("cover_letter", ""),
        tailored_summary=content.get("tailored_summary", ""),
        tailored_resume=content.get("tailored_resume", resume.extracted_text),
        generation=content.get("generation", {}),
        application_checklist={
            "resume_accuracy": False,
            "cover_letter_reviewed": False,
            "job_requirements_checked": False,
            "application_questions_checked": False,
        },
    )

    db.add(draft)
    db.commit()
    db.refresh(draft)

    return {
        **draft_payload(draft),
        "approval_required": True,
    }


@router.get("")
def list_drafts(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    drafts = (
        db.query(ApplicationDraft)
        .filter(ApplicationDraft.user_id == user.id)
        .order_by(ApplicationDraft.id.desc())
        .all()
    )

    return [draft_payload(draft) for draft in drafts]


@router.get("/{draft_id}")
def get_draft(
    draft_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    draft = db.query(ApplicationDraft).filter(
        ApplicationDraft.id == draft_id,
        ApplicationDraft.user_id == user.id,
    ).first()

    if not draft:
        raise HTTPException(404, "Application draft not found")

    return draft_payload(draft)


@router.patch("/{draft_id}")
def update_draft(
    draft_id: int,
    data: DraftUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    draft = db.query(ApplicationDraft).filter(
        ApplicationDraft.id == draft_id,
        ApplicationDraft.user_id == user.id,
    ).first()

    if not draft:
        raise HTTPException(404, "Application draft not found")

    draft.tailored_summary = data.tailored_summary
    draft.cover_letter = data.cover_letter
    draft.tailored_resume = data.tailored_resume
    draft.application_checklist = data.application_checklist

    required_checks = {
        "resume_accuracy",
        "cover_letter_reviewed",
        "job_requirements_checked",
        "application_questions_checked",
    }

    completed_checks = {
        key for key, value in data.application_checklist.items() if value
    }

    draft.status = (
        "ready_to_apply"
        if required_checks.issubset(completed_checks)
        else "pending_review"
    )

    # Deliberately preserve draft.generation.
    # Editing application content must not rewrite its generation history.

    db.commit()
    db.refresh(draft)

    return draft_payload(draft)
