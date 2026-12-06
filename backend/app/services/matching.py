import re

WEIGHTS = {"skills": 0.25, "seniority": 0.20, "responsibilities": 0.20, "domain": 0.15, "location": 0.10, "compensation": 0.10}

def tokens(text: str) -> set[str]:
    return {x for x in re.findall(r"[a-zA-Z0-9+#.]+", text.lower()) if len(x) > 1}

def score_job(profile: dict, job: dict, preferences: dict | None = None) -> dict:
    preferences = preferences or {}
    description = job.get("description", "")
    desc_tokens = tokens(description + " " + job.get("title", ""))
    skills = [s for s in profile.get("skills", []) if isinstance(s, str)]
    matched = [s for s in skills if tokens(s) & desc_tokens]
    skill_score = len(matched) / max(1, len(skills)) * 100
    roles = profile.get("roles", [])
    title_tokens = tokens(job.get("title", ""))
    role_score = 100 if any(tokens(r) & title_tokens for r in roles) else 55
    preferred_seniority = preferences.get("seniority_levels") or []
    if preferred_seniority:
        title_lower = job.get("title", "").lower()
        if any(level.lower() in title_lower for level in preferred_seniority):
            role_score = min(100, role_score + 15)
        else:
            role_score = max(35, role_score - 10)
    responsibility_score = min(100, len(tokens(description) & tokens("automation testing quality engineering test strategy framework leadership API agent AI")) * 12)
    domains = profile.get("domains", [])
    domain_score = 100 if any(tokens(d) & desc_tokens for d in domains) else 45
    remote = job.get("remote_type", "unknown").lower()
    loc_score = 100 if remote in {"remote", "worldwide", "remote-worldwide"} else (65 if remote in {"hybrid", "onsite", "unknown"} else 35)
    salary_score = 70 if job.get("salary_text") else 50
    breakdown = {"skills": round(skill_score, 1), "seniority": round(role_score, 1), "responsibilities": round(responsibility_score, 1), "domain": round(domain_score, 1), "location": round(loc_score, 1), "compensation": round(salary_score, 1)}
    score = round(sum(breakdown[k] * WEIGHTS[k] for k in WEIGHTS), 1)
    missing = [s for s in skills if s not in matched][:8]
    explanation = f"Matched skills: {', '.join(matched[:10]) or 'limited direct skill overlap'}. "
    if missing: explanation += f"Potential gaps: {', '.join(missing)}. "
    explanation += "This is an initial heuristic score; verify location eligibility, seniority and compensation against the original listing."
    return {"score": score, "breakdown": breakdown, "explanation": explanation}
