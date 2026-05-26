"""Helper tests."""
from src.utils.helpers import extract_domain, job_fingerprint, normalize_text, sha256_hex


def test_extract_domain_strips_www():
    assert extract_domain("https://www.LinkedIn.com/in/foo") == "linkedin.com"


def test_normalize_text_lowercases_and_collapses():
    assert normalize_text("  HOW   well  do you know German? ") == "how well do you know german?"


def test_job_fingerprint_stable():
    a = job_fingerprint("https://x.co/1", "Engineer", "ACME")
    b = job_fingerprint("https://x.co/1", "engineer", "acme")
    assert a == b
    assert len(a) == 64


def test_sha256_hex_deterministic():
    assert sha256_hex("abc") == sha256_hex("abc")
