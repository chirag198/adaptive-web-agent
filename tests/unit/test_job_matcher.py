"""Job matcher pure-logic tests (no DB)."""
import types

from src.services.job_matcher import JobMatcherService, _extract_skills


def test_extract_skills():
    assert _extract_skills({"professional": {"skills": ["Python", "SQL"]}}) == {"python", "sql"}


def test_location_score_remote():
    job = types.SimpleNamespace(remote_type="remote", location="Remote")
    crit = types.SimpleNamespace(remote_only=True, locations=["Remote"])
    assert JobMatcherService._location_score(job, crit) == 100


def test_location_score_mismatch():
    job = types.SimpleNamespace(remote_type="onsite", location="Seattle")
    crit = types.SimpleNamespace(remote_only=False, locations=["NYC"])
    assert JobMatcherService._location_score(job, crit) == 0


def test_experience_score_in_band():
    assert JobMatcherService._experience_score("senior", 7) == 100


def test_salary_score_above_min():
    job = types.SimpleNamespace(salary_min=120000)
    crit = types.SimpleNamespace(salary_min=100000)
    assert JobMatcherService._salary_score(job, crit) == 100
