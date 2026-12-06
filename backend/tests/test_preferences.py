from datetime import datetime, timezone
from types import SimpleNamespace
from app.services.preferences import job_matches_preferences, next_run


def pref(**overrides):
    values = dict(
        work_arrangements=["remote", "hybrid"], locations=["Worldwide"],
        employment_types=["full-time", "contract"], visa_sponsorship="preferred",
        allow_unknown_eligibility=True, frequency="daily", schedule_time="09:00",
        schedule_weekday=0, schedule_monthday=1, timezone="Asia/Kolkata",
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def test_remote_job_matches_remote_preference():
    job = SimpleNamespace(remote_type="remote", location="Worldwide", eligibility_text="Not specified", employment_type="Full-time", visa_sponsorship="unknown")
    assert job_matches_preferences(job, pref())


def test_office_job_is_not_included_when_only_remote_selected():
    job = SimpleNamespace(remote_type="onsite", location="India", eligibility_text="India", employment_type="Full-time", visa_sponsorship="no")
    assert not job_matches_preferences(job, pref(work_arrangements=["remote"], allow_unknown_eligibility=False))


def test_unknown_work_arrangement_can_be_allowed():
    job = SimpleNamespace(remote_type="onsite_or_unspecified", location="Unspecified", eligibility_text="candidate country eligibility not specified", employment_type=None, visa_sponsorship="unknown")
    assert job_matches_preferences(job, pref(work_arrangements=["remote"], allow_unknown_eligibility=True))


def test_required_sponsorship_excludes_unknown():
    job = SimpleNamespace(remote_type="remote", location="Worldwide", eligibility_text="Worldwide", employment_type="Full-time", visa_sponsorship="unknown")
    assert not job_matches_preferences(job, pref(visa_sponsorship="required"))


def test_next_daily_run_is_future():
    p = pref(schedule_time="09:00")
    now = datetime(2026, 12, 1, 4, 0, tzinfo=timezone.utc)  # 09:30 IST
    assert next_run(p, now) > now
