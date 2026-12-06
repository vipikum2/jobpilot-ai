from app.services.job_sources import normalize_arbeitnow, normalize_remoteok, _eligibility, _sponsorship


def test_remoteok_normalization_keeps_attribution_and_does_not_assume_sponsorship():
    row = normalize_remoteok({
        "id": "123", "position": "Senior QA Automation Engineer",
        "company": "Example Co", "location": "Worldwide",
        "description": "Cypress test automation and quality engineering",
        "url": "https://remoteok.com/remote-jobs/123-example",
        "tags": ["qa", "automation"], "salary_min": 90000, "salary_max": 120000,
    })
    assert row is not None
    assert row["source"] == "remoteok"
    assert row["url"].startswith("https://remoteok.com/")
    assert row["eligibility_status"] == "worldwide"
    assert row["visa_sponsorship"] == "unknown"


def test_arbeitnow_normalization_does_not_confuse_job_location_with_candidate_eligibility():
    row = normalize_arbeitnow({
        "slug": "qa-role", "title": "QA Engineer", "company_name": "Example GmbH",
        "location": "Berlin, Germany", "remote": True,
        "description": "Quality assurance, Cypress and test automation",
        "url": "https://www.arbeitnow.com/view/qa-role", "visa_sponsorship": True,
    })
    assert row is not None
    assert row["remote_type"] == "remote"
    assert row["eligibility_status"] == "unknown"
    assert row["visa_sponsorship"] == "yes"


def test_unknown_eligibility_and_sponsorship_are_not_guessed():
    assert _eligibility("") == "unknown"
    assert _eligibility("Berlin, Germany") == "unknown"
    assert _sponsorship(None) == "unknown"
