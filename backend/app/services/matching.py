import re

WEIGHTS = {"skills": 0.25, "seniority": 0.20, "responsibilities": 0.20, "domain": 0.15, "location": 0.10, "compensation": 0.10}

# Jobs below this score, or without title/keyword alignment to the resume, are
# not stored as matches for that resume.
MIN_MATCH_SCORE = 45

STOPWORDS = {
    "and", "or", "the", "a", "an", "to", "of", "in", "for", "with", "on", "at",
    "by", "from", "as", "is", "are", "be", "we", "you", "your", "our", "their",
    "this", "that", "it", "will", "can", "using", "use", "work", "working",
    "role", "job", "team", "teams", "company", "companies", "experience",
    "years", "year", "strong", "good", "etc", "plus", "about", "into", "have",
    "has", "who", "what", "all", "any", "more", "other", "including", "across",
}

TITLE_NOISE = {
    "senior", "junior", "lead", "staff", "principal", "architect", "engineer",
    "engineering", "developer", "manager", "intern", "mid", "remote", "onsite",
    "hybrid", "contract", "full", "part", "time", "the", "of", "and", "for",
    "a", "an", "sr", "jr", "i", "ii", "iii", "iv",
}


def tokens(text: str) -> set[str]:
    values = {x.lower().strip(".") for x in re.findall(r"[a-zA-Z0-9+#.]+", text or "")}
    return {value for value in values if len(value) > 1 and value not in STOPWORDS}


def _title_tokens(text: str) -> set[str]:
    return tokens(text) - TITLE_NOISE


def _title_alignment(profile: dict, title: str) -> float:
    """Share of the job title's meaningful words that appear in the resume's roles/headline."""
    title_tokens = _title_tokens(title)
    role_source = " ".join(profile.get("roles") or []) + " " + (profile.get("headline") or "")
    role_tokens = _title_tokens(role_source)
    if not title_tokens or not role_tokens:
        return 0.0
    return len(title_tokens & role_tokens) / len(title_tokens)


def _skill_matches(skill: str, job_tokens: set[str]) -> bool:
    """A skill counts only when all of its meaningful words appear in the job text."""
    parts = tokens(skill)
    return bool(parts) and parts.issubset(job_tokens)


def should_keep_match(profile: dict, result: dict) -> bool:
    """Drop jobs with no role/keyword connection to this resume."""
    if not any(profile.get(key) for key in ("skills", "roles", "headline", "summary")):
        return True
    return bool(result.get("relevant")) and result.get("score", 0) >= MIN_MATCH_SCORE


def score_job(profile: dict, job: dict, preferences: dict | None = None) -> dict:
    preferences = preferences or {}
    description = job.get("description", "")
    title = job.get("title", "")
    desc_tokens = tokens(description) | tokens(title)

    skills = [s for s in profile.get("skills", []) if isinstance(s, str)]
    matched = [s for s in skills if _skill_matches(s, desc_tokens)]
    skill_score = len(matched) / max(1, len(skills)) * 100

    roles = [r for r in profile.get("roles", []) if isinstance(r, str)]
    headline = profile.get("headline") or ""
    alignment = _title_alignment(profile, title)
    role_score = 15 + 85 * alignment if alignment else 15

    preferred_seniority = preferences.get("seniority_levels") or []
    if preferred_seniority:
        title_lower = title.lower()
        if any(str(level).lower() in title_lower for level in preferred_seniority):
            role_score = min(100, role_score + 10)
        else:
            role_score = max(10, role_score - 10)

    resume_keywords = tokens(
        " ".join(
            skills
            + roles
            + [str(d) for d in profile.get("domains", []) if isinstance(d, str)]
            + [headline, profile.get("summary") or ""]
        )
    )
    shared_keywords = tokens(description) & resume_keywords
    keyword_denominator = max(8, min(len(resume_keywords), 40))
    responsibility_score = min(100, len(shared_keywords) / keyword_denominator * 100)

    domains = profile.get("domains", [])
    domain_score = 100 if any(tokens(str(d)) & desc_tokens for d in domains) else 45

    remote = str(job.get("remote_type") or "unknown").lower()
    loc_score = 100 if remote in {"remote", "worldwide", "remote-worldwide"} else (65 if remote in {"hybrid", "onsite", "unknown"} else 35)
    salary_score = 70 if job.get("salary_text") else 50

    breakdown = {
        "skills": round(skill_score, 1),
        "seniority": round(role_score, 1),
        "responsibilities": round(responsibility_score, 1),
        "domain": round(domain_score, 1),
        "location": round(loc_score, 1),
        "compensation": round(salary_score, 1),
    }
    score = round(sum(breakdown[k] * WEIGHTS[k] for k in WEIGHTS), 1)

    role_connected = alignment > 0
    strong_keyword_fit = responsibility_score >= 40 and skill_score >= 40
    relevant = role_connected or strong_keyword_fit or not (skills or roles or headline)

    missing = [s for s in skills if s not in matched][:8]
    explanation = f"Matched skills: {', '.join(matched[:10]) or 'limited direct skill overlap'}. "
    if not role_connected:
        explanation += f"The job title ({title or 'unknown'}) does not align with the resume roles. "
    if missing:
        explanation += f"Potential gaps: {', '.join(missing)}. "
    explanation += "This is an initial heuristic score; verify location eligibility, seniority and compensation against the original listing."

    return {
        "score": score,
        "breakdown": breakdown,
        "explanation": explanation,
        "relevant": relevant,
    }

