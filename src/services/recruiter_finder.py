"""Recruiter finder — 5-tier fallback strategy."""
from __future__ import annotations

import re
from dataclasses import dataclass

import httpx
from email_validator import EmailNotValidError, validate_email

from src.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RecruiterCandidate:
    email: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    full_name: str | None = None
    title: str | None = None
    linkedin_url: str | None = None
    confidence: int = 0
    source: str = ""


EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
COMMON_PATTERNS = [
    "{first}.{last}",
    "{first}{last}",
    "{first}",
    "{f}{last}",
    "{first}_{last}",
    "recruiting",
    "careers",
    "hr",
    "jobs",
    "talent",
]


class RecruiterFinder:
    def __init__(self) -> None:
        self._http = httpx.AsyncClient(timeout=10)

    async def close(self) -> None:
        await self._http.aclose()

    async def find(
        self, *, company: str, company_domain: str, posting_text: str | None = None
    ) -> RecruiterCandidate | None:
        # Strategy 1: extract from posting
        if posting_text:
            for m in EMAIL_RE.findall(posting_text):
                if company_domain and company_domain.split(".")[0] in m.lower():
                    return RecruiterCandidate(email=m, confidence=95, source="posting")
            # also accept any email found
            for m in EMAIL_RE.findall(posting_text):
                return RecruiterCandidate(email=m, confidence=80, source="posting")

        # Strategy 2: Hunter.io
        if settings.hunter_io_api_key and company_domain:
            candidate = await self._hunter_lookup(company_domain)
            if candidate and candidate.email:
                return candidate

        # Strategy 3: pattern guess + format-validate
        if company_domain:
            for pat in ("recruiting", "careers", "hr", "jobs", "talent"):
                email = f"{pat}@{company_domain}"
                if self._format_ok(email):
                    return RecruiterCandidate(email=email, confidence=55, source="pattern_match")

        return None

    async def _hunter_lookup(self, domain: str) -> RecruiterCandidate | None:
        try:
            r = await self._http.get(
                "https://api.hunter.io/v2/domain-search",
                params={"domain": domain, "api_key": settings.hunter_io_api_key, "limit": 5},
            )
            r.raise_for_status()
            data = r.json().get("data") or {}
            emails = data.get("emails", [])
            # prefer recruiter / HR / talent
            recruiter = next(
                (
                    e
                    for e in emails
                    if any(k in (e.get("position") or "").lower() for k in ("recruit", "talent", "hr", "people"))
                ),
                None,
            ) or (emails[0] if emails else None)
            if not recruiter:
                return None
            return RecruiterCandidate(
                email=recruiter.get("value"),
                first_name=recruiter.get("first_name"),
                last_name=recruiter.get("last_name"),
                title=recruiter.get("position"),
                linkedin_url=recruiter.get("linkedin"),
                confidence=int(recruiter.get("confidence", 70)),
                source="hunter_io",
            )
        except Exception as e:
            logger.warning("hunter_lookup_failed", error=str(e))
            return None

    @staticmethod
    def _format_ok(email: str) -> bool:
        try:
            validate_email(email, check_deliverability=False)
            return True
        except EmailNotValidError:
            return False
