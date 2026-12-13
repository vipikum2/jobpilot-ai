import asyncio
from datetime import datetime, timezone
from app.models.entities import Job, Resume, JobMatch
from app.models.preferences import JobSearchPreference, SearchRun
from app.services.job_sources import discover_from_sources
from app.services.matching import score_job, should_keep_match
from app.services.preferences import job_matches_preferences, next_run


def perform_user_search(db, user_id: int, trigger: str = "manual"):
    pref = db.query(JobSearchPreference).filter_by(user_id=user_id).first()
    if not pref:
        pref = JobSearchPreference(user_id=user_id)
        db.add(pref); db.flush()
    run = SearchRun(user_id=user_id, trigger=trigger, status="running")
    db.add(run); db.commit(); db.refresh(run)
    try:
        fetched = asyncio.run(discover_from_sources(["remoteok", "arbeitnow"], 300))
        inserted = updated = unchanged = 0
        for item in fetched["jobs"]:
            existing = db.query(Job).filter_by(source=item["source"], source_job_id=item["source_job_id"]).first()
            if existing:
                changed = False
                for key, value in item.items():
                    if key not in {"source", "source_job_id"} and getattr(existing, key) != value:
                        setattr(existing, key, value); changed = True
                existing.status = "active"
                if changed: updated += 1
                else: unchanged += 1
            else:
                db.add(Job(**item)); inserted += 1
        db.commit()
        resume = db.query(Resume).filter_by(user_id=user_id).order_by(Resume.id.desc()).first()
        matched_count = 0
        if resume:
            active_jobs = db.query(Job).filter(Job.status == "active", Job.source != "jobpilot_demo").all()
            db.query(JobMatch).filter_by(user_id=user_id, resume_id=resume.id).delete(synchronize_session=False)
            for job in active_jobs:
                if not job_matches_preferences(job, pref):
                    continue
                result = score_job(resume.profile, {"title": job.title, "description": job.description, "remote_type": job.remote_type, "salary_text": job.salary_text}, {"seniority_levels": pref.seniority_levels})
                if not should_keep_match(resume.profile, result):
                    continue
                db.add(JobMatch(user_id=user_id, job_id=job.id, resume_id=resume.id, score=result["score"], breakdown=result["breakdown"], explanation=result["explanation"]))
                matched_count += 1
        now = datetime.now(timezone.utc)
        pref.last_run_at = now
        pref.next_run_at = next_run(pref, now)
        run.status = "completed"
        run.inserted, run.updated, run.unchanged, run.matched = inserted, updated, unchanged, matched_count
        run.summary = f"Fetched {len(fetched['jobs'])}; {inserted} new; {updated} updated; {matched_count} matches. Sources: {fetched['sources']}"
        run.finished_at = now
        db.commit()
        return {"inserted": inserted, "updated": updated, "unchanged": unchanged, "matched": matched_count, "total_fetched": len(fetched["jobs"]), "sources": fetched["sources"]}
    except Exception as exc:
        db.rollback()
        run = db.query(SearchRun).filter_by(id=run.id).first()
        if run:
            run.status = "failed"; run.summary = str(exc)[:1000]; run.finished_at = datetime.now(timezone.utc); db.commit()
        raise
