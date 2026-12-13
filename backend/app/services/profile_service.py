import re

from app.services.llm_service import complete_json_with_status

PROFILE_PROMPT = (
    "Extract a candidate profile faithfully from the resume. Do not invent facts. "
    "Infer the candidate's actual profession from the resume itself (for example "
    "software engineer, data engineer, QA/SDET, DevOps, designer, product manager); "
    "never assume a job family. Return JSON with keys: headline, years_experience, "
    "seniority, skills (array), domains (array), roles (array), locations (array), "
    "achievements (array), summary. Use null/empty arrays when unknown."
)

SKILL_KEYWORDS = [
    # Languages
    "Python", "JavaScript", "TypeScript", "Java", "C#", "C++", "Go", "Rust",
    "Ruby", "PHP", "Kotlin", "Swift", "Scala", "Dart", "SQL", "HTML", "CSS", "Bash",
    # Web and backend
    "React", "Angular", "Vue", "Svelte", "Next.js", "Node.js", "Express", "Django",
    "Flask", "FastAPI", "Spring Boot", ".NET", "Ruby on Rails", "GraphQL", "REST",
    "gRPC", "Microservices", "WebSockets",
    # Data and ML
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "Kafka", "Spark",
    "Airflow", "Pandas", "NumPy", "ETL", "Snowflake", "BigQuery", "Tableau",
    "Power BI", "Machine Learning", "Deep Learning", "NLP", "LLM", "PyTorch",
    "TensorFlow", "Scikit-learn", "Data Pipelines", "Data Warehouse",
    # Cloud and DevOps
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins",
    "GitHub Actions", "GitLab CI", "CI/CD", "Linux", "Prometheus", "Grafana", "Nginx",
    # Mobile and embedded
    "iOS", "Android", "React Native", "Flutter", "Embedded C", "RTOS", "Firmware",
    # Quality engineering
    "Cypress", "Playwright", "Selenium", "Appium", "PyTest", "JUnit", "TestNG",
    "Mocha", "Jest", "Postman", "Test Automation", "Performance Testing",
    "API Testing", "Quality Assurance", "SDET", "Test Strategy",
    # Security and networking
    "Penetration Testing", "OWASP", "SIEM", "SOC", "Incident Response", "TCP/IP",
    "Switching and Routing", "SS7", "SIGTRAN", "GTPv2", "Diameter", "TL1", "OTN",
    "ROADM", "DWDM", "LiteLLM", "MCP", "LangGraph",
    # Product and delivery
    "Figma", "User Research", "Agile", "Scrum", "Jira",
]

# Role labels with the phrases that indicate them in resume text. Order is the
# tie-breaker, so more specific families come before broad ones.
ROLE_FAMILIES = [
    ("QA Automation Engineer", ("quality assurance", "qa engineer", "qa automation", "qa lead", "test automation", "test engineer", "software tester", "software testing", "sdet", "quality engineer", "quality engineering", "manual testing")),
    ("Data Engineer", ("data engineer", "data pipeline", "etl developer", "big data engineer")),
    ("Data Scientist", ("data scientist", "machine learning scientist", "statistical model")),
    ("Data Analyst", ("data analyst", "business intelligence analyst", "bi analyst")),
    ("Machine Learning Engineer", ("machine learning engineer", "ml engineer", "ai engineer", "deep learning engineer")),
    ("DevOps Engineer", ("devops", "dev ops", "site reliability", "sre", "platform engineer", "infrastructure engineer")),
    ("Cloud Engineer", ("cloud engineer", "cloud architect", "aws engineer", "azure engineer")),
    ("Security Engineer", ("security engineer", "security analyst", "cybersecurity", "penetration tester", "application security", "soc analyst")),
    ("Mobile Developer", ("android developer", "ios developer", "mobile developer", "mobile engineer")),
    ("Frontend Developer", ("frontend", "front-end", "front end", "ui developer", "react developer", "web developer")),
    ("Backend Developer", ("backend", "back-end", "back end", "api developer", "server side")),
    ("Full Stack Developer", ("full stack", "full-stack", "fullstack")),
    ("Embedded Engineer", ("embedded", "firmware", "rtos")),
    ("Network Engineer", ("network engineer", "network administrator", "telecom engineer")),
    ("Database Administrator", ("database administrator", "dba", "database engineer")),
    ("Software Engineer", ("software engineer", "software developer", "application developer", "programmer", "software development")),
    ("Solutions Architect", ("solutions architect", "software architect", "technical architect")),
    ("Engineering Manager", ("engineering manager", "development manager", "head of engineering", "tech lead")),
    ("Product Manager", ("product manager", "product owner")),
    ("Business Analyst", ("business analyst", "systems analyst")),
    ("Designer", ("ux designer", "ui designer", "product designer", "graphic designer")),
]

DOMAIN_KEYWORDS = [
    "Telecom", "Networking", "Crypto", "Fintech", "Blockchain", "AI", "SaaS",
    "E-commerce", "Healthcare", "Banking", "Insurance", "Gaming", "Media",
    "Education", "Logistics", "Retail", "Cloud", "Cybersecurity", "Data Platform",
]

DETERMINISTIC_GENERATION = {
    "mode": "fallback",
    "provider": "deterministic",
    "model": "keyword-fallback",
    "fallback_used": True,
    "fallback_reason": "The configured AI provider could not build the profile; keywords were read from the resume text.",
}


def _find_keywords(text: str, candidates: list[str]) -> list[str]:
    lower = text.lower()
    found: list[str] = []
    for name in candidates:
        key = name.lower()
        if len(key) <= 3 and key.isalpha():
            matched = re.search(rf"\b{re.escape(key)}\b", lower) is not None
        else:
            matched = key in lower
        if matched:
            found.append(name)
    return found


def _detect_seniority(text: str) -> str | None:
    lower = text[:4000].lower()
    for level in ("principal", "staff", "architect", "lead", "senior", "junior", "intern"):
        if re.search(rf"\b{level}\b", lower):
            return level.capitalize()
    return None


def _detect_years(text: str) -> int | None:
    values = [int(value) for value in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)", text[:8000].lower())]
    values = [value for value in values if 0 < value < 50]
    return max(values) if values else None


def _detect_roles(text: str) -> list[tuple[str, int]]:
    lower = text.lower()
    header = lower[:400]
    scored: list[tuple[str, int]] = []
    for label, markers in ROLE_FAMILIES:
        score = sum(lower.count(marker) + 2 * header.count(marker) for marker in markers)
        if score:
            scored.append((label, score))
    return sorted(scored, key=lambda item: item[1], reverse=True)


def _infer_role_from_skills(skills: list[str]) -> str:
    joined = {skill.lower() for skill in skills}
    if joined & {"cypress", "playwright", "selenium", "appium", "pytest", "test automation", "quality assurance", "sdet"}:
        return "QA Automation Engineer"
    if joined & {"machine learning", "deep learning", "pytorch", "tensorflow", "scikit-learn", "nlp"}:
        return "Machine Learning Engineer"
    if joined & {"react", "angular", "vue", "next.js"}:
        return "Frontend Developer"
    if joined & {"django", "flask", "fastapi", "spring boot", "node.js", "express", ".net"}:
        return "Backend Developer"
    if joined & {"aws", "azure", "gcp", "kubernetes", "terraform", "ansible", "docker"}:
        return "Cloud Engineer"
    if joined & {"sql", "postgresql", "mysql", "snowflake", "bigquery", "etl"}:
        return "Data Engineer"
    return "Professional"


def fallback_profile(text: str, generation: dict | None = None) -> dict:
    """Build a deterministic, resume-derived profile without assuming QA.

    Used when the LLM provider is unavailable. It extracts the actual role,
    seniority, years, skills and domains found in the resume text so matching
    still reflects the candidate rather than a fixed persona.
    """
    skills = _find_keywords(text, SKILL_KEYWORDS)
    domains = _find_keywords(text, DOMAIN_KEYWORDS)
    scored_roles = _detect_roles(text)
    roles = [label for label, _ in scored_roles[:3]] or [_infer_role_from_skills(skills)]
    seniority = _detect_seniority(text)
    years = _detect_years(text)
    headline = f"{seniority} {roles[0]}" if seniority else roles[0]

    summary = (
        f"Profile extracted from the resume with deterministic keyword matching: "
        f"{headline}"
        + (f", {years}+ years of experience" if years else "")
        + f", skills in {', '.join(skills[:10]) or 'none detected'}."
    )
    return {
        "headline": headline,
        "years_experience": years,
        "seniority": seniority,
        "skills": skills,
        "domains": domains,
        "roles": roles,
        "locations": [],
        "achievements": [],
        "summary": summary,
        "generation": generation or dict(DETERMINISTIC_GENERATION),
    }


async def build_profile(text: str) -> dict:
    generation = dict(DETERMINISTIC_GENERATION)
    try:
        result, generation = await complete_json_with_status(PROFILE_PROMPT, text[:24000])
        if result and isinstance(result, dict):
            for key in ("skills", "domains", "roles", "locations", "achievements"):
                if not isinstance(result.get(key), list):
                    result[key] = []
            if not result.get("headline"):
                result["headline"] = fallback_profile(text)["headline"]
            result["generation"] = generation
            return result
    except Exception as exc:
        generation = dict(DETERMINISTIC_GENERATION, fallback_reason=f"Profile extraction failed: {type(exc).__name__}")
    return fallback_profile(text, generation)
