from app.services.job_sources import _is_relevant
from app.services.matching import score_job, should_keep_match
from app.services.profile_service import fallback_profile

DEVELOPER_RESUME = """
Jane Doe
Senior Software Developer
jane@example.com

Summary
8 years of experience building backend services and web applications.

Skills
Python, Django, PostgreSQL, AWS, Docker, REST APIs

Experience
Built REST APIs in Python and Django, deployed on AWS with Docker.
"""

QA_RESUME = """
Alex Rao
Senior QA Automation Engineer

Summary
10 years of experience in quality engineering and test automation.

Skills
Cypress, Selenium, PyTest, Test Automation, API Testing
"""


def test_fallback_profile_follows_the_resume_role_instead_of_assuming_qa():
    profile = fallback_profile(DEVELOPER_RESUME)
    assert "QA" not in profile["headline"]
    assert "Software" in profile["headline"] or "Developer" in profile["headline"]
    assert "Python" in profile["skills"]
    assert "Django" in profile["skills"]
    assert profile["years_experience"] == 8
    assert profile["generation"]["mode"] == "fallback"


def test_fallback_profile_keeps_qa_roles_for_qa_resumes():
    profile = fallback_profile(QA_RESUME)
    assert "QA" in profile["headline"]
    assert {"Cypress", "Selenium", "PyTest"}.issubset(set(profile["skills"]))


def test_developer_resume_ranks_developer_job_above_qa_job_and_drops_qa_match():
    profile = fallback_profile(DEVELOPER_RESUME)
    developer_job = {
        "title": "Senior Software Engineer",
        "description": "Build REST APIs in Python and Django. Deploy services to AWS with Docker and PostgreSQL.",
        "remote_type": "remote",
    }
    qa_job = {
        "title": "QA Automation Engineer",
        "description": "Own Cypress test automation, quality engineering and release testing.",
        "remote_type": "remote",
    }

    developer_result = score_job(profile, developer_job)
    qa_result = score_job(profile, qa_job)

    assert developer_result["score"] > qa_result["score"]
    assert should_keep_match(profile, developer_result) is True
    assert should_keep_match(profile, qa_result) is False


def test_job_discovery_accepts_broad_technology_roles_but_not_non_technical_roles():
    assert _is_relevant("Senior Software Engineer", "Build APIs in Python")
    assert _is_relevant("Data Engineer", "Airflow and Spark pipelines")
    assert not _is_relevant("Account Executive", "Own the sales quota for the region")
