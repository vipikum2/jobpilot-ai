"""Public job-board adapters for JobPilot.

Only public feeds are used. Every record retains its original listing URL and
source attribution. Eligibility and sponsorship are never inferred from the
word "remote"; they remain unknown unless the source explicitly says otherwise.
"""
from __future__ import annotations

import asyncio
import hashlib
import re
from html import unescape
from typing import Any

import httpx

USER_AGENT = "JobPilotAI/0.2 (personal job discovery; contact: admin@localhost)"

# Job discovery ingests broad technology roles. Which of them actually match a
# candidate is decided per resume by the matching service, not by a fixed role
# filter here.
TECH_TITLE_TERMS = (
    "software", "developer", "engineer", "engineering", "programmer",
    "architect", "devops", "sre", "site reliability", "platform", "backend",
    "back-end", "frontend", "front-end", "full stack", "full-stack",
    "fullstack", "mobile", "android", "ios", "cloud", "security", "data",
    "database", "analyst", "scientist", "administrator", "network", "systems",
    "integration", "api", "web", "qa", "quality assurance", "quality engineer",
    "quality engineering", "test", "tester", "sdet", "automation", "embedded",
    "firmware", "machine learning", "artificial intelligence", "tech lead",
    "technical lead", "product manager", "product owner", "ux", "ui designer",
)

DESCRIPTION_TECH_SIGNALS = (
    "software development", "software engineering", "api", "cloud", "database",
    "python", "java", "javascript", "typescript", "react", "node", "docker",
    "kubernetes", "aws", "machine learning", "devops", "security",
    "test automation", "quality assurance", "data pipeline",
)


def _plain_text(value: Any) -> str:
    text = unescape(str(value or ""))
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _has_term(haystack: str, term: str) -> bool:
    if len(term) <= 4 and " " not in term:
        return re.search(rf"\b{re.escape(term)}\b", haystack) is not None
    return term in haystack


def _is_relevant(title: str, description: str, tags: list[str] | None = None) -> bool:
    haystack = f"{title} {' '.join(tags or [])}".lower()
    if any(_has_term(haystack, term) for term in TECH_TITLE_TERMS):
        return True
    # Some feeds use generic titles; accept these only when the description
    # contains several technology signals.
    desc = description.lower()
    return sum(signal in desc for signal in DESCRIPTION_TECH_SIGNALS) >= 2


def _eligibility(text: str) -> str:
    value = (text or "").strip().lower()
    if not value:
        return "unknown"
    if any(term in value for term in ("worldwide", "anywhere", "work from anywhere", "global remote")):
        return "worldwide"
    if "india" in value:
        return "india_eligible"
    return "unknown"


def _sponsorship(value: Any) -> str:
    if value is True:
        return "yes"
    if value is False:
        return "no"
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"yes", "true", "available", "provided", "sponsored"}:
            return "yes"
        if normalized in {"no", "false", "not available", "not provided", "none"}:
            return "no"
    return "unknown"


def normalize_remoteok(item: dict[str, Any]) -> dict[str, Any] | None:
    title = _plain_text(item.get("position") or item.get("title"))
    company = _plain_text(item.get("company"))
    description = _plain_text(item.get("description"))
    tags = item.get("tags") if isinstance(item.get("tags"), list) else []
    if not title or not company or not _is_relevant(title, description, tags):
        return None
    source_id = str(item.get("id") or item.get("slug") or "").strip()
    url = str(item.get("url") or "").strip()
    if not source_id and url:
        source_id = hashlib.sha256(url.encode()).hexdigest()[:32]
    if not source_id or not url.startswith("https://"):
        return None
    location = _plain_text(item.get("location")) or "Remote (location not specified)"
    eligibility_text = location if item.get("location") else "Not stated by source"
    salary_min, salary_max = item.get("salary_min"), item.get("salary_max")
    salary = None
    if salary_min or salary_max:
        salary = f"USD {salary_min or '?'}–{salary_max or '?'} per year"
    return {
        "source": "remoteok", "source_job_id": source_id,
        "title": title[:255], "company": company[:255],
        "location": location[:255], "remote_type": "remote",
        "description": description or "Description not supplied by source.",
        "url": url, "salary_text": salary,
        "employment_type": None,
        "eligibility_text": eligibility_text[:500],
        "eligibility_status": _eligibility(eligibility_text),
        "visa_sponsorship": "unknown",
    }


def normalize_arbeitnow(item: dict[str, Any]) -> dict[str, Any] | None:
    title = _plain_text(item.get("title"))
    company = _plain_text(item.get("company_name") or item.get("company"))
    description = _plain_text(item.get("description"))
    tags = item.get("tags") if isinstance(item.get("tags"), list) else []
    if not title or not company or not _is_relevant(title, description, tags):
        return None
    url = str(item.get("url") or "").strip()
    source_id = str(item.get("slug") or item.get("id") or "").strip()
    if not source_id and url:
        source_id = hashlib.sha256(url.encode()).hexdigest()[:32]
    if not source_id or not url.startswith("https://"):
        return None
    location = _plain_text(item.get("location")) or "Not specified"
    is_remote = bool(item.get("remote"))
    # Arbeitnow's location is the job location, not necessarily a candidate
    # residence restriction, so it is not used to claim India eligibility.
    eligibility_text = f"Work location: {location}; candidate country eligibility not specified"
    salary = _plain_text(item.get("salary")) or None
    return {
        "source": "arbeitnow", "source_job_id": source_id,
        "title": title[:255], "company": company[:255],
        "location": location[:255], "remote_type": "remote" if is_remote else "onsite_or_unspecified",
        "description": description or "Description not supplied by source.",
        "url": url, "salary_text": salary,
        "employment_type": _plain_text(item.get("job_type")) or None,
        "eligibility_text": eligibility_text[:500],
        "eligibility_status": "unknown",
        "visa_sponsorship": _sponsorship(item.get("visa_sponsorship")),
    }


async def _get_json(client: httpx.AsyncClient, url: str, params: dict[str, Any] | None = None) -> Any:
    response = await client.get(url, params=params)
    response.raise_for_status()
    return response.json()


async def fetch_remoteok(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    payload = await _get_json(client, "https://remoteok.com/api")
    if not isinstance(payload, list):
        return []
    normalized = [normalize_remoteok(row) for row in payload if isinstance(row, dict)]
    return [row for row in normalized if row]


async def fetch_arbeitnow(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    payload = await _get_json(client, "https://www.arbeitnow.com/api/job-board-api", {"page": 1})
    rows = payload.get("data", []) if isinstance(payload, dict) else []
    normalized = [normalize_arbeitnow(row) for row in rows if isinstance(row, dict)]
    return [row for row in normalized if row]


async def discover_from_sources(sources: list[str], max_results: int = 300) -> dict[str, Any]:
    allowed = {"remoteok": fetch_remoteok, "arbeitnow": fetch_arbeitnow}
    selected = list(dict.fromkeys(s for s in sources if s in allowed))
    if not selected:
        raise ValueError("Choose at least one supported source: remoteok, arbeitnow")
    timeout = httpx.Timeout(25.0, connect=10.0)
    limits = httpx.Limits(max_connections=4, max_keepalive_connections=2)
    async with httpx.AsyncClient(timeout=timeout, limits=limits,
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json"}) as client:
        async def run_one(name: str):
            try:
                rows = await allowed[name](client)
                return name, rows[:max_results], None
            except Exception as exc:  # source-specific failure must not hide other results
                return name, [], f"{type(exc).__name__}: {str(exc)[:240]}"
        results = await asyncio.gather(*(run_one(name) for name in selected))
    return {
        "sources": {
            name: {"fetched": len(rows), "error": error}
            for name, rows, error in results
        },
        "jobs": [row for _, rows, _ in results for row in rows][:max_results],
    }
