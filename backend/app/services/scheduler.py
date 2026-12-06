"""Small single-process scheduler for the local/dev deployment.

A database-backed due-time is the source of truth. The worker merely polls
for due users, so a process restart does not lose scheduled searches.
"""
import threading
from datetime import datetime, timezone
from app.core.database import SessionLocal
from app.models.preferences import JobSearchPreference
from app.services.discovery_runner import perform_user_search

_stop_event = threading.Event()
_worker: threading.Thread | None = None


def run_due_searches():
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        due = db.query(JobSearchPreference).filter(
            JobSearchPreference.search_enabled.is_(True),
            JobSearchPreference.next_run_at.is_not(None),
            JobSearchPreference.next_run_at <= now,
        ).all()
        user_ids = [p.user_id for p in due]
        for user_id in user_ids:
            try:
                perform_user_search(db, user_id, "scheduled")
            except Exception as exc:
                print(f"[JobPilot scheduler] user {user_id} search failed: {exc}")
    finally:
        db.close()


def _worker_loop():
    while not _stop_event.is_set():
        try:
            run_due_searches()
        except Exception as exc:
            print(f"[JobPilot scheduler] polling failed: {exc}")
        _stop_event.wait(30)


def start_scheduler():
    global _worker
    if _worker and _worker.is_alive():
        return
    _stop_event.clear()
    _worker = threading.Thread(target=_worker_loop, name="jobpilot-scheduler", daemon=True)
    _worker.start()


def stop_scheduler():
    _stop_event.set()
    if _worker and _worker.is_alive():
        _worker.join(timeout=3)
