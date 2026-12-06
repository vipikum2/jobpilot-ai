import json
from pathlib import Path

def test_resume_fixture_contains_core_telecom_and_ai_experience():
    path = Path(__file__).parent / "fixtures" / "vipin_resume_profile.json"
    profile = json.loads(path.read_text())
    assert "Cypress" in profile["skills"]
    assert "GTPv2" in profile["skills"]
    assert "Agentic AI" in profile["skills"]
    assert "Ciena" in " ".join(profile["experience_highlights"])
    assert profile["preferences_to_configure_per_user"]["minimum_compensation_usd_annual"] == 85000
