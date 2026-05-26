"""General helpers."""
from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse


def extract_domain(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
    except Exception:
        return ""
    return host.removeprefix("www.").lower()


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def sha256_hex(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def job_fingerprint(url: str, title: str, company: str) -> str:
    return sha256_hex(f"{url}|{title.strip().lower()}|{company.strip().lower()}")
