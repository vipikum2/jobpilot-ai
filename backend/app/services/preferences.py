from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

DEFAULTS = {
    "work_arrangements": ["remote", "hybrid", "office"], "locations": ["Worldwide"],
    "employment_types": ["full-time", "contract"],
    "seniority_levels": ["senior", "lead", "staff", "principal", "architect"],
    "minimum_salary": None, "salary_currency": "USD", "visa_sponsorship": "preferred",
    "allow_unknown_eligibility": True, "search_enabled": True,
    "frequency": "daily", "schedule_time": "09:00", "schedule_weekday": 0,
    "schedule_monthday": 1, "timezone": "Asia/Kolkata",
}


def next_run(preferences, now=None):
    now = now or datetime.now(timezone.utc)
    tz = ZoneInfo(preferences.timezone or "Asia/Kolkata")
    local_now = now.astimezone(tz)
    hour, minute = map(int, (preferences.schedule_time or "09:00").split(":"))
    candidate = local_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    frequency = preferences.frequency.lower()
    if frequency == "daily":
        if candidate <= local_now: candidate += timedelta(days=1)
    elif frequency == "weekly":
        days = (int(preferences.schedule_weekday) - candidate.weekday()) % 7
        candidate += timedelta(days=days)
        if candidate <= local_now: candidate += timedelta(days=7)
    else:
        day = min(max(int(preferences.schedule_monthday), 1), 28)
        candidate = candidate.replace(day=day)
        if candidate <= local_now:
            year, month = candidate.year, candidate.month + 1
            if month == 13: year, month = year + 1, 1
            candidate = candidate.replace(year=year, month=month, day=day)
    return candidate.astimezone(timezone.utc)


def preferences_dict(pref):
    return {key: getattr(pref, key) for key in DEFAULTS} | {
        "next_run_at": pref.next_run_at.isoformat() if pref.next_run_at else None,
        "last_run_at": pref.last_run_at.isoformat() if pref.last_run_at else None,
    }


def job_matches_preferences(job, pref):
    arrangements = {x.lower() for x in (pref.work_arrangements or [])}
    remote_type = (job.remote_type or "unknown").lower()
    normalized = "remote" if remote_type in {"remote", "worldwide", "remote-worldwide"} else "hybrid" if "hybrid" in remote_type else "office" if remote_type in {"onsite", "on-site", "office"} else "unknown"
    if arrangements and normalized not in arrangements and not (normalized == "unknown" and pref.allow_unknown_eligibility):
        return False
    locs = [x.lower() for x in (pref.locations or [])]
    if locs and "worldwide" not in locs:
        haystack = f"{job.location} {job.eligibility_text} {job.eligibility_status}".lower()
        if not any(loc in haystack for loc in locs):
            if not (pref.allow_unknown_eligibility and (not job.eligibility_text or "not specified" in job.eligibility_text.lower())):
                return False
    employment = {x.lower() for x in (pref.employment_types or [])}
    if employment and job.employment_type and job.employment_type.lower() not in employment:
        return False
    if pref.visa_sponsorship == "required" and job.visa_sponsorship != "yes":
        return False
    return True
