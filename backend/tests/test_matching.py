from app.services.matching import score_job

def test_matching_returns_bounded_score_and_breakdown():
    profile = {"skills": ["Python", "Cypress"], "roles": ["Senior SDET"], "domains": ["Fintech"]}
    job = {"title": "Senior SDET", "description": "Python Cypress automation in fintech", "remote_type": "remote", "salary_text": "$100k"}
    result = score_job(profile, job)
    assert 0 <= result["score"] <= 100
    assert set(result["breakdown"]) == {"skills", "seniority", "responsibilities", "domain", "location", "compensation"}
