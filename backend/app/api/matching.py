from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.database import get_db
from app.models.entities import User, Resume, Job, JobMatch, UserJobAction
from app.schemas.api import MatchRequest
from app.services.matching import score_job, should_keep_match
from app.models.preferences import JobSearchPreference
from app.services.preferences import job_matches_preferences

router = APIRouter(prefix="/matching", tags=["matching"])


def latest_resume(db: Session, user: User) -> Resume | None:
    return db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.id.desc()).first()


def match_resume(db: Session, user: User, resume: Resume, job_ids: list[int] | None = None) -> list[dict]:
    """Score active jobs against one resume and replace that resume's stored matches."""
    query = db.query(Job).filter(Job.status == "active", Job.source != "jobpilot_demo")
    if job_ids: query = query.filter(Job.id.in_(job_ids))
    dismissed_ids = [row.job_id for row in db.query(UserJobAction).filter_by(user_id=user.id, is_dismissed=True).all()]
    if dismissed_ids: query = query.filter(~Job.id.in_(dismissed_ids))
    preferences = db.query(JobSearchPreference).filter_by(user_id=user.id).first()
    # Replace prior results for this resume so refreshes do not accumulate duplicates.
    db.query(JobMatch).filter(
        JobMatch.user_id == user.id,
        JobMatch.resume_id == resume.id,
    ).delete(synchronize_session=False)
    results = []
    for job in query.limit(500).all():
        if preferences and not job_matches_preferences(job, preferences):
            continue
        result = score_job(resume.profile, {"title": job.title, "description": job.description, "remote_type": job.remote_type, "salary_text": job.salary_text}, {"seniority_levels": preferences.seniority_levels if preferences else []})
        if not should_keep_match(resume.profile, result):
            continue
        match = JobMatch(user_id=user.id, job_id=job.id, resume_id=resume.id, score=result["score"], breakdown=result["breakdown"], explanation=result["explanation"])
        db.add(match)
        results.append({"job_id": job.id, **result})
    db.commit()
    return sorted(results, key=lambda x: x["score"], reverse=True)


@router.post("/run")
def run_matching(data: MatchRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == data.resume_id, Resume.user_id == user.id).first()
    if not resume: raise HTTPException(404, "Resume not found")
    return match_resume(db, user, resume, data.job_ids)

@router.get("/results")
def match_results(user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Only the newest resume is active, so older resumes' stored matches must not leak into views.
    resume = latest_resume(db, user)
    if not resume:
        return []
    dismissed_ids = [row.job_id for row in db.query(UserJobAction).filter_by(user_id=user.id, is_dismissed=True).all()]
    rows_query = db.query(JobMatch, Job).join(Job, Job.id == JobMatch.job_id).filter(JobMatch.user_id == user.id, JobMatch.resume_id == resume.id)
    if dismissed_ids: rows_query = rows_query.filter(~Job.id.in_(dismissed_ids))
    rows = rows_query.order_by(JobMatch.score.desc()).limit(200).all()
    action_rows = db.query(UserJobAction).filter_by(user_id=user.id).all()
    shortlisted_ids = {row.job_id for row in action_rows if row.is_shortlisted and not row.is_dismissed}
    return [{"id": j.id, "is_shortlisted": j.id in shortlisted_ids, "job_id": j.id, "title": j.title, "company": j.company, "location": j.location, "remote_type": j.remote_type, "url": j.url, "source": j.source, "eligibility_text": j.eligibility_text, "eligibility_status": j.eligibility_status, "visa_sponsorship": j.visa_sponsorship, "score": m.score, "breakdown": m.breakdown, "explanation": m.explanation} for m, j in rows]
