"""Job crawler — pluggable per-source scrapers with rate limiting + dedup."""
from __future__ import annotations

import asyncio
import re
import uuid
from datetime import UTC, datetime
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.constants import JOB_CRAWL_DELAY_SECONDS
from src.models import Job
from src.services.local_inference import embed_text
from src.utils.helpers import extract_domain, job_fingerprint
from src.utils.logging import get_logger
from src.utils.metrics import jobs_discovered_total

logger = get_logger(__name__)


class RateLimiter:
    def __init__(self, delay_seconds: float = JOB_CRAWL_DELAY_SECONDS):
        self._last_call: dict[str, float] = {}
        self.delay = delay_seconds

    async def wait(self, source: str) -> None:
        now = asyncio.get_event_loop().time()
        last = self._last_call.get(source, 0.0)
        wait = self.delay - (now - last)
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_call[source] = asyncio.get_event_loop().time()


class SourceScanner:
    """Base scanner. Subclass per job board.

    For MVP/test environments without network access, scanners are pluggable —
    a search() method returns a list of dicts that JobCrawlerService will
    persist + dedupe.
    """

    source: str = "generic"

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        raise NotImplementedError


class StubScanner(SourceScanner):
    """Deterministic offline scanner — useful for tests and dev without network."""

    def __init__(self, source: str = "linkedin"):
        self.source = source

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        return [
            {
                "external_id": f"{self.source}-{i}-{abs(hash(query))%9999}",
                "title": f"{query} Engineer",
                "company": f"Example Co {i}",
                "url": f"https://{self.source}.example/jobs/{i}",
                "location": location or "Remote",
                "salary_min": 100_000 + i * 5_000,
                "salary_max": 150_000 + i * 5_000,
                "description": f"We're hiring a {query} engineer.",
                "tech_stack": ["Python", "AI", "Cloud"],
                "easy_apply": i % 2 == 0,
                "remote_type": "remote",
            }
            for i in range(min(limit, 5))
        ]


class JobCrawlerService:
    def __init__(self, db: AsyncSession, scanners: Iterable[SourceScanner] | None = None):
        self.db = db
        self.scanners = list(scanners) if scanners is not None else [
            StubScanner("linkedin"),
            StubScanner("indeed"),
            StubScanner("glassdoor"),
        ]
        self.rate_limiter = RateLimiter()

    async def crawl_all(
        self, queries: list[str], locations: list[str] | None = None, per_query_limit: int = 25
    ) -> list[Job]:
        results: list[Job] = []
        for scanner in self.scanners:
            for query in queries:
                for loc in locations or [None]:
                    await self.rate_limiter.wait(scanner.source)
                    try:
                        items = await scanner.search(query, location=loc, limit=per_query_limit)
                    except Exception as e:
                        logger.warning("scanner_failed", source=scanner.source, error=str(e))
                        continue
                    for item in items:
                        job = await self._upsert_job(scanner.source, item)
                        if job:
                            results.append(job)
                            jobs_discovered_total.labels(source=scanner.source).inc()
        await self.db.flush()
        return results

    async def _upsert_job(self, source: str, data: dict) -> Job | None:
        fp = job_fingerprint(data["url"], data["title"], data["company"])
        existing = await self.db.scalar(select(Job).where(Job.fingerprint == fp))
        if existing:
            existing.last_updated_at = datetime.now(UTC)
            return None  # not "discovered" again

        title_emb = embed_text(data["title"])
        desc_emb = embed_text(data.get("description", "") or data["title"])
        job = Job(
            source=source,
            external_id=data.get("external_id"),
            url=data["url"],
            title=data["title"],
            company=data["company"],
            company_domain=data.get("company_domain") or _guess_domain(data["company"]),
            location=data.get("location"),
            salary_min=data.get("salary_min"),
            salary_max=data.get("salary_max"),
            salary_currency=data.get("salary_currency", "USD"),
            description=data.get("description"),
            requirements=data.get("requirements"),
            responsibilities=data.get("responsibilities"),
            benefits=data.get("benefits"),
            tech_stack=data.get("tech_stack"),
            job_type=data.get("job_type"),
            experience_level=data.get("experience_level"),
            remote_type=data.get("remote_type"),
            industry=data.get("industry"),
            company_size=data.get("company_size"),
            application_url=data.get("application_url") or data["url"],
            easy_apply=data.get("easy_apply", False),
            fingerprint=fp,
            title_embedding=title_emb,
            description_embedding=desc_emb,
        )
        self.db.add(job)
        await self.db.flush()
        return job


def _guess_domain(company: str) -> str:
    slug = re.sub(r"[^a-z0-9]", "", company.lower())[:30]
    return f"{slug}.com" if slug else ""
