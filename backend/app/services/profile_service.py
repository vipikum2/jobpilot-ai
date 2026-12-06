import re
from app.services.llm_service import complete_json

PROFILE_PROMPT = "Extract a candidate profile faithfully. Do not invent facts. Return JSON with keys: headline, years_experience, seniority, skills (array), domains (array), roles (array), locations (array), achievements (array), summary. Use null/empty arrays when unknown."

def fallback_profile(text: str) -> dict:
    lower = text.lower()
    skills = [s for s in ["Cypress", "JavaScript", "Python", "PyTest", "Appium", "Selenium", "REST", "gRPC", "TL1", "GTPv2", "Diameter", "SS7", "SIGTRAN", "OTN", "ROADM", "DWDM", "LiteLLM", "MCP", "LangGraph", "GitHub Actions", "Jenkins"] if s.lower() in lower]
    domains = [d for d in ["Telecom", "Networking", "Crypto", "Fintech", "Blockchain", "AI Quality Engineering"] if d.lower() in lower]
    return {"headline": "Senior QA Automation Engineer / QA Lead", "years_experience": 15, "seniority": "Senior / Lead", "skills": skills, "domains": domains, "roles": ["Senior SDET", "QA Lead", "QA Architect", "AI Quality Engineer"], "locations": [], "achievements": [], "summary": "Profile extracted using deterministic keyword fallback; configure Ollama for richer extraction."}

async def build_profile(text: str) -> dict:
    try:
        profile = await complete_json(PROFILE_PROMPT, text[:24000])
        if profile and isinstance(profile, dict): return profile
    except Exception:
        pass
    return fallback_profile(text)
