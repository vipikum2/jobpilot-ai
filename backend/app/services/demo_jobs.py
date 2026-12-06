"""Curated demo records for validating the JobPilot ingestion-to-matching flow.

These are fictional/sample listings, not live vacancies. Replace this service with
real source adapters when the end-to-end workflow has been verified.
"""
from sqlalchemy.orm import Session
from app.models.entities import Job

DEMO_JOBS = [
    {
        "source": "jobpilot_demo",
        "source_job_id": "demo-sdet-001",
        "title": "Senior QA Automation Engineer",
        "company": "Example FinTech Labs",
        "location": "India (Remote)",
        "remote_type": "remote",
        "description": (
            "Fictional demo role. Build and maintain test automation frameworks using "
            "JavaScript, Cypress, Python and API testing. Own regression strategy, "
            "CI/CD integration, test reporting, flaky test analysis and quality metrics. "
            "Collaborate with engineering teams in a fintech environment. Senior-level "
            "experience and mentoring skills are preferred."
        ),
        "url": "https://example.com/demo-jobs/sdet-001",
        "salary_text": "Demo range: USD 70,000-90,000",
        "employment_type": "full-time",
    },
    {
        "source": "jobpilot_demo",
        "source_job_id": "demo-aiqe-002",
        "title": "Lead AI Quality Engineer",
        "company": "Example AI Systems",
        "location": "Worldwide (Remote)",
        "remote_type": "remote-worldwide",
        "description": (
            "Fictional demo role. Lead quality engineering for AI-powered applications. "
            "Design Python automation frameworks, evaluate LLM outputs, build agentic "
            "testing workflows, integrate model APIs and create CI/CD quality gates. "
            "Experience with prompt evaluation, API testing, observability, mentoring "
            "and test strategy is valuable."
        ),
        "url": "https://example.com/demo-jobs/aiqe-002",
        "salary_text": "Not specified (demo listing)",
        "employment_type": "full-time",
    },
    {
        "source": "jobpilot_demo",
        "source_job_id": "demo-qa-003",
        "title": "Staff SDET - Platform Engineering",
        "company": "Example Cloud Platform",
        "location": "Europe / India (Remote, subject to hiring eligibility)",
        "remote_type": "remote",
        "description": (
            "Fictional demo role. Architect scalable test automation for distributed "
            "platform services. Use Python, JavaScript, REST APIs, contract testing, "
            "Docker and GitHub Actions. Drive test strategy, reliability engineering, "
            "framework architecture, cross-team quality standards and technical mentoring."
        ),
        "url": "https://example.com/demo-jobs/sdet-003",
        "salary_text": None,
        "employment_type": "full-time",
    },
    {
        "source": "jobpilot_demo",
        "source_job_id": "demo-crypto-004",
        "title": "Senior QA Engineer - Blockchain and Payments",
        "company": "Example Digital Assets",
        "location": "Dubai, UAE (Hybrid; relocation eligibility to be confirmed)",
        "remote_type": "hybrid",
        "description": (
            "Fictional demo role. Test blockchain and crypto payment products, wallet "
            "flows, transaction APIs and backend services. Develop automation using "
            "Python and JavaScript, validate REST and event-driven systems, own release "
            "regression and collaborate with product and engineering teams."
        ),
        "url": "https://example.com/demo-jobs/blockchain-004",
        "salary_text": "Demo range: AED 25,000-32,000 per month",
        "employment_type": "full-time",
    },
    {
        "source": "jobpilot_demo",
        "source_job_id": "demo-test-005",
        "title": "QA Automation Architect",
        "company": "Example Enterprise Software",
        "location": "United Kingdom (Remote within UK; sponsorship not confirmed)",
        "remote_type": "remote",
        "description": (
            "Fictional demo role. Define enterprise test architecture and automation "
            "strategy. Build reusable frameworks with Cypress, JavaScript and Python; "
            "integrate automation into CI/CD pipelines; improve test coverage, reporting, "
            "performance and cross-browser quality. Lead and mentor distributed teams."
        ),
        "url": "https://example.com/demo-jobs/architect-005",
        "salary_text": "Demo range: GBP 80,000-95,000",
        "employment_type": "full-time",
    },
    {
        "source": "jobpilot_demo",
        "source_job_id": "demo-contract-006",
        "title": "Senior Cypress Automation Consultant",
        "company": "Example Quality Consulting",
        "location": "Worldwide (Contract; client approval required)",
        "remote_type": "remote-worldwide",
        "description": (
            "Fictional demo contract. Deliver Cypress and JavaScript automation for "
            "web applications, create page-object and component abstractions, validate "
            "REST APIs, stabilize flaky tests and configure GitHub Actions CI/CD. "
            "Work independently with global engineering teams and communicate quality risks."
        ),
        "url": "https://example.com/demo-jobs/cypress-006",
        "salary_text": "Demo rate: USD 60-80 per hour",
        "employment_type": "contract",
    },
]


def seed_demo_jobs(db: Session) -> dict[str, int]:
    """Insert demo jobs once; repeated calls do not create duplicates."""
    inserted = 0
    skipped = 0

    for item in DEMO_JOBS:
        existing = (
            db.query(Job)
            .filter(
                Job.source == item["source"],
                Job.source_job_id == item["source_job_id"],
            )
            .first()
        )
        if existing:
            skipped += 1
            continue
        db.add(Job(**item))
        inserted += 1

    db.commit()
    total = (
        db.query(Job)
        .filter(Job.source == "jobpilot_demo", Job.status == "active")
        .count()
    )
    return {"inserted": inserted, "skipped": skipped, "total_demo_jobs": total}
