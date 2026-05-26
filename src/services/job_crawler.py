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


class RemoteOKScanner(SourceScanner):
    """Real scanner against https://remoteok.com/api (public JSON, no auth).

    Filters client-side by a simple keyword check across position/description/tags.
    """

    source = "remoteok"
    API = "https://remoteok.com/api"

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "job-assistant/1.0"}) as cx:
                r = await cx.get(self.API)
                r.raise_for_status()
                data = r.json()
        except Exception as e:
            logger.warning("remoteok_fetch_failed", error=str(e))
            return []

        # First element is metadata; skip dicts without 'id'/'position'
        q = (query or "").lower()
        out: list[dict] = []
        for item in data:
            if not isinstance(item, dict) or not item.get("position"):
                continue
            haystack = " ".join(
                str(item.get(k, "")) for k in ("position", "description", "tags", "company")
            ).lower()
            if q and q not in haystack:
                # also try splitting query into words and accept if any matches
                if not any(w in haystack for w in q.split() if len(w) > 2):
                    continue
            salary_min = item.get("salary_min") or None
            salary_max = item.get("salary_max") or None
            tags = item.get("tags") or []
            out.append(
                {
                    "external_id": f"remoteok-{item.get('id')}",
                    "title": item.get("position"),
                    "company": item.get("company") or "Unknown",
                    "url": item.get("url") or item.get("apply_url") or f"https://remoteok.com/remote-jobs/{item.get('id')}",
                    "location": item.get("location") or "Remote",
                    "salary_min": int(salary_min) if salary_min else None,
                    "salary_max": int(salary_max) if salary_max else None,
                    "description": (item.get("description") or "")[:5000],
                    "tech_stack": tags if isinstance(tags, list) else None,
                    "easy_apply": False,
                    "remote_type": "remote",
                    "application_url": item.get("apply_url") or item.get("url"),
                }
            )
            if len(out) >= limit:
                break
        return out


def _location_matches(item_loc: str, wanted: str | None) -> bool:
    """Country/keyword fuzzy match for free-text location strings."""
    if not wanted:
        return True
    w = wanted.lower().strip()
    if not w or w == "remote":
        return True
    il = (item_loc or "").lower()
    # country aliases
    aliases = {
        "germany": ["germany", "deutschland", "de ", " de,", "berlin", "munich", "münchen", "hamburg", "frankfurt", "köln", "cologne"],
        "netherlands": ["netherlands", "holland", "amsterdam", "rotterdam", "the hague", "utrecht", "eindhoven", "nl "],
        "poland": ["poland", "polska", "warsaw", "warszawa", "kraków", "krakow", "wrocław", "gdańsk", "gdansk"],
        "dubai": ["dubai", "uae", "united arab emirates", "abu dhabi"],
        "uk": ["united kingdom", "uk", "england", "london", "manchester"],
        "usa": ["united states", "usa", "us ", " us,", "new york", "san francisco", "remote us"],
    }
    for key, keywords in aliases.items():
        if w == key or w in key or key in w:
            return any(k in il for k in keywords)
    return w in il


class ArbeitnowScanner(SourceScanner):
    """Real scanner for Arbeitnow (https://arbeitnow.com/api/job-board-api).

    EU-focused — strong coverage in Germany, Netherlands, Poland.
    Public JSON, no auth, ~100 jobs per page.
    """

    source = "arbeitnow"
    API = "https://www.arbeitnow.com/api/job-board-api"

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "job-assistant/1.0"}) as cx:
                r = await cx.get(self.API)
                r.raise_for_status()
                payload = r.json()
        except Exception as e:
            logger.warning("arbeitnow_fetch_failed", error=str(e))
            return []

        items = payload.get("data") if isinstance(payload, dict) else payload
        if not isinstance(items, list):
            return []

        q = (query or "").lower()
        out: list[dict] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            title = item.get("title") or ""
            description = item.get("description") or ""
            tags = item.get("tags") or []
            haystack = " ".join([title, description, " ".join(tags), item.get("company_name") or ""]).lower()
            if q and q not in haystack and not any(w in haystack for w in q.split() if len(w) > 2):
                continue
            item_loc = item.get("location") or ""
            if not _location_matches(item_loc, location):
                continue
            out.append(
                {
                    "external_id": f"arbeitnow-{item.get('slug') or item.get('url')}",
                    "title": title,
                    "company": item.get("company_name") or "Unknown",
                    "url": item.get("url"),
                    "location": item_loc or location or "EU",
                    "description": description[:5000],
                    "tech_stack": tags if isinstance(tags, list) else None,
                    "remote_type": "remote" if item.get("remote") else None,
                    "job_type": (item.get("job_types") or [None])[0] if item.get("job_types") else None,
                    "application_url": item.get("url"),
                }
            )
            if len(out) >= limit:
                break
        return out


class RemotiveScanner(SourceScanner):
    """Real scanner for Remotive (https://remotive.com/api/remote-jobs).

    Worldwide remote jobs; supports ?search=<query> server-side.
    """

    source = "remotive"
    API = "https://remotive.com/api/remote-jobs"

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        params: dict[str, str] = {"limit": str(min(limit * 2, 50))}
        if query:
            params["search"] = query
        try:
            async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "job-assistant/1.0"}) as cx:
                r = await cx.get(self.API, params=params)
                r.raise_for_status()
                payload = r.json()
        except Exception as e:
            logger.warning("remotive_fetch_failed", error=str(e))
            return []

        items = payload.get("jobs") if isinstance(payload, dict) else []
        if not isinstance(items, list):
            return []

        out: list[dict] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            item_loc = item.get("candidate_required_location") or "Worldwide"
            if location and location.lower() not in ("remote", "worldwide", ""):
                # Remotive jobs are remote, but some specify regions; allow if any wanted-region or "Worldwide"
                if "worldwide" not in item_loc.lower() and not _location_matches(item_loc, location):
                    continue
            tags = item.get("tags") or []
            sal = item.get("salary") or ""
            out.append(
                {
                    "external_id": f"remotive-{item.get('id')}",
                    "title": item.get("title"),
                    "company": item.get("company_name") or "Unknown",
                    "url": item.get("url"),
                    "location": item_loc,
                    "description": (item.get("description") or "")[:5000],
                    "tech_stack": tags if isinstance(tags, list) else None,
                    "remote_type": "remote",
                    "job_type": item.get("job_type"),
                    "salary_min": _parse_salary_min(sal),
                    "salary_max": _parse_salary_max(sal),
                    "application_url": item.get("url"),
                }
            )
            if len(out) >= limit:
                break
        return out


def _parse_salary_min(s: str) -> int | None:
    nums = re.findall(r"(\d{2,3}[,.]?\d{3}|\d{2,3}k)", (s or "").lower())
    if not nums:
        return None
    n = nums[0].replace(",", "").replace(".", "")
    return int(n[:-1]) * 1000 if n.endswith("k") else int(n)


def _parse_salary_max(s: str) -> int | None:
    nums = re.findall(r"(\d{2,3}[,.]?\d{3}|\d{2,3}k)", (s or "").lower())
    if len(nums) < 2:
        return None
    n = nums[1].replace(",", "").replace(".", "")
    return int(n[:-1]) * 1000 if n.endswith("k") else int(n)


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


# ---------- Adzuna (50+ countries, free key) ----------

_ADZUNA_COUNTRY = {
    "germany": "de", "deutschland": "de", "de": "de",
    "netherlands": "nl", "holland": "nl", "nl": "nl",
    "poland": "pl", "polska": "pl", "pl": "pl",
    "dubai": "ae", "uae": "ae", "united arab emirates": "ae",
    "uk": "gb", "united kingdom": "gb", "england": "gb",
    "usa": "us", "united states": "us", "us": "us",
    "france": "fr", "spain": "es", "italy": "it", "austria": "at",
    "switzerland": "ch", "belgium": "be", "ireland": "ie", "india": "in",
    "australia": "au", "canada": "ca", "singapore": "sg", "brazil": "br",
}


class AdzunaScanner(SourceScanner):
    """Adzuna public Search API (https://developer.adzuna.com).

    Requires ADZUNA_APP_ID + ADZUNA_APP_KEY. Free tier: 250 calls/month/IP.
    Locations are mapped to country codes (de/nl/pl/ae/...).
    """

    source = "adzuna"
    API = "https://api.adzuna.com/v1/api/jobs/{country}/search/1"

    def __init__(self, app_id: str, app_key: str):
        self.app_id = app_id
        self.app_key = app_key

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        country = "gb"  # default
        if location:
            country = _ADZUNA_COUNTRY.get(location.lower().strip(), "gb")

        params = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "results_per_page": min(limit, 50),
            "what": query or "",
            "content-type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as cx:
                r = await cx.get(self.API.format(country=country), params=params)
                r.raise_for_status()
                payload = r.json()
        except Exception as e:
            logger.warning("adzuna_fetch_failed", country=country, error=str(e))
            return []

        out: list[dict] = []
        for item in payload.get("results", []) or []:
            if not isinstance(item, dict):
                continue
            out.append(
                {
                    "external_id": f"adzuna-{item.get('id')}",
                    "title": item.get("title"),
                    "company": (item.get("company") or {}).get("display_name") or "Unknown",
                    "url": item.get("redirect_url"),
                    "location": (item.get("location") or {}).get("display_name") or country.upper(),
                    "description": (item.get("description") or "")[:5000],
                    "salary_min": int(item["salary_min"]) if item.get("salary_min") else None,
                    "salary_max": int(item["salary_max"]) if item.get("salary_max") else None,
                    "remote_type": "remote" if "remote" in (item.get("title") or "").lower() else None,
                    "application_url": item.get("redirect_url"),
                }
            )
            if len(out) >= limit:
                break
        return out


# ---------- Per-company career pages (Greenhouse, Lever, Ashby, SmartRecruiters) ----------


class GreenhouseScanner(SourceScanner):
    """Greenhouse public job board API.

    URL form: https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true
    Examples of tokens: airbnb, stripe, figma, anthropic, openai, instacart.
    """

    source = "greenhouse"

    def __init__(self, company_token: str):
        self.company_token = company_token
        self.source = f"greenhouse:{company_token}"
        self._url = f"https://boards-api.greenhouse.io/v1/boards/{company_token}/jobs"

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=10.0) as cx:
                r = await cx.get(self._url, params={"content": "true"})
                r.raise_for_status()
                payload = r.json()
        except Exception as e:
            logger.warning("greenhouse_fetch_failed", company=self.company_token, error=str(e))
            return []

        q = (query or "").lower()
        out: list[dict] = []
        for item in payload.get("jobs", []) or []:
            title = item.get("title") or ""
            content = item.get("content") or ""
            departments = ", ".join(d.get("name", "") for d in (item.get("departments") or []))
            haystack = f"{title} {content} {departments}".lower()
            if q and q not in haystack and not any(w in haystack for w in q.split() if len(w) > 2):
                continue
            loc_obj = item.get("location") or {}
            item_loc = loc_obj.get("name") or ""
            if not _location_matches(item_loc, location):
                continue
            out.append(
                {
                    "external_id": f"greenhouse-{self.company_token}-{item.get('id')}",
                    "title": title,
                    "company": self.company_token.replace("-", " ").title(),
                    "url": item.get("absolute_url"),
                    "location": item_loc or "Various",
                    "description": _strip_html(content)[:5000],
                    "remote_type": "remote" if "remote" in item_loc.lower() else None,
                    "application_url": item.get("absolute_url"),
                }
            )
            if len(out) >= limit:
                break
        return out


class LeverScanner(SourceScanner):
    """Lever public postings API.

    URL form: https://api.lever.co/v0/postings/{company}?mode=json
    Examples: netflix, github, eventbrite, mozilla.
    """

    source = "lever"

    def __init__(self, company_token: str):
        self.company_token = company_token
        self.source = f"lever:{company_token}"
        self._url = f"https://api.lever.co/v0/postings/{company_token}"

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=10.0) as cx:
                r = await cx.get(self._url, params={"mode": "json"})
                r.raise_for_status()
                payload = r.json()
        except Exception as e:
            logger.warning("lever_fetch_failed", company=self.company_token, error=str(e))
            return []

        q = (query or "").lower()
        out: list[dict] = []
        for item in payload if isinstance(payload, list) else []:
            title = item.get("text") or ""
            description = item.get("descriptionPlain") or item.get("description") or ""
            categories = item.get("categories") or {}
            tags = " ".join(str(v) for v in categories.values())
            haystack = f"{title} {description} {tags}".lower()
            if q and q not in haystack and not any(w in haystack for w in q.split() if len(w) > 2):
                continue
            item_loc = categories.get("location") or ""
            if not _location_matches(item_loc, location):
                continue
            out.append(
                {
                    "external_id": f"lever-{self.company_token}-{item.get('id')}",
                    "title": title,
                    "company": self.company_token.replace("-", " ").title(),
                    "url": item.get("hostedUrl") or item.get("applyUrl"),
                    "location": item_loc or "Various",
                    "description": _strip_html(description)[:5000],
                    "job_type": categories.get("commitment"),
                    "remote_type": "remote" if "remote" in item_loc.lower() else None,
                    "application_url": item.get("applyUrl") or item.get("hostedUrl"),
                }
            )
            if len(out) >= limit:
                break
        return out


class AshbyScanner(SourceScanner):
    """Ashby public job-board API.

    URL form: https://api.ashbyhq.com/posting-api/job-board/{org}
    Examples: notion, ramp, vercel, linear, posthog.
    """

    source = "ashby"

    def __init__(self, company_token: str):
        self.company_token = company_token
        self.source = f"ashby:{company_token}"
        self._url = f"https://api.ashbyhq.com/posting-api/job-board/{company_token}"

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=10.0) as cx:
                r = await cx.get(self._url, params={"includeCompensation": "true"})
                r.raise_for_status()
                payload = r.json()
        except Exception as e:
            logger.warning("ashby_fetch_failed", company=self.company_token, error=str(e))
            return []

        q = (query or "").lower()
        out: list[dict] = []
        for item in payload.get("jobs", []) or []:
            title = item.get("title") or ""
            description = item.get("descriptionPlain") or ""
            department = item.get("department") or ""
            haystack = f"{title} {description} {department}".lower()
            if q and q not in haystack and not any(w in haystack for w in q.split() if len(w) > 2):
                continue
            item_loc = item.get("location") or ""
            if not _location_matches(item_loc, location):
                continue
            out.append(
                {
                    "external_id": f"ashby-{self.company_token}-{item.get('id')}",
                    "title": title,
                    "company": self.company_token.replace("-", " ").title(),
                    "url": item.get("jobUrl") or item.get("applyUrl"),
                    "location": item_loc or "Various",
                    "description": description[:5000],
                    "remote_type": "remote" if item.get("isRemote") else None,
                    "application_url": item.get("applyUrl") or item.get("jobUrl"),
                }
            )
            if len(out) >= limit:
                break
        return out


class SmartRecruitersScanner(SourceScanner):
    """SmartRecruiters public postings API.

    URL form: https://api.smartrecruiters.com/v1/companies/{company}/postings
    Examples: bosch, ikea, allianz.
    """

    source = "smartrecruiters"

    def __init__(self, company_token: str):
        self.company_token = company_token
        self.source = f"smartrecruiters:{company_token}"
        self._url = f"https://api.smartrecruiters.com/v1/companies/{company_token}/postings"

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=10.0) as cx:
                r = await cx.get(self._url, params={"limit": min(limit * 2, 100)})
                r.raise_for_status()
                payload = r.json()
        except Exception as e:
            logger.warning("smartrecruiters_fetch_failed", company=self.company_token, error=str(e))
            return []

        q = (query or "").lower()
        out: list[dict] = []
        for item in payload.get("content", []) or []:
            title = item.get("name") or ""
            haystack = title.lower()
            if q and q not in haystack and not any(w in haystack for w in q.split() if len(w) > 2):
                continue
            location_obj = item.get("location") or {}
            item_loc = ", ".join(filter(None, [location_obj.get("city"), location_obj.get("country")]))
            if not _location_matches(item_loc, location):
                continue
            out.append(
                {
                    "external_id": f"smartrecruiters-{self.company_token}-{item.get('id')}",
                    "title": title,
                    "company": (item.get("company") or {}).get("name") or self.company_token.title(),
                    "url": item.get("ref"),
                    "location": item_loc or "Various",
                    "description": "",
                    "remote_type": "remote" if location_obj.get("remote") else None,
                    "application_url": item.get("ref"),
                }
            )
            if len(out) >= limit:
                break
        return out


# ---------- JSearch (RapidAPI) — aggregates LinkedIn, Indeed, Glassdoor, ZipRecruiter ----------


class JSearchScanner(SourceScanner):
    """JSearch aggregator via RapidAPI.

    https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch
    Requires RAPIDAPI_KEY. Free tier 200 req/month. Aggregates LinkedIn,
    Indeed, Glassdoor, ZipRecruiter under one query.
    """

    source = "jsearch"
    API = "https://jsearch.p.rapidapi.com/search"

    def __init__(self, rapidapi_key: str):
        self.rapidapi_key = rapidapi_key

    async def search(self, query: str, location: str | None = None, limit: int = 25) -> list[dict]:
        import httpx

        q = query or "software engineer"
        if location and location.lower() != "remote":
            q = f"{q} in {location}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as cx:
                r = await cx.get(
                    self.API,
                    params={"query": q, "num_pages": "1"},
                    headers={
                        "x-rapidapi-key": self.rapidapi_key,
                        "x-rapidapi-host": "jsearch.p.rapidapi.com",
                    },
                )
                r.raise_for_status()
                payload = r.json()
        except Exception as e:
            logger.warning("jsearch_fetch_failed", error=str(e))
            return []

        out: list[dict] = []
        for item in payload.get("data", []) or []:
            if not isinstance(item, dict):
                continue
            publisher = item.get("job_publisher") or "jsearch"
            out.append(
                {
                    "external_id": f"jsearch-{item.get('job_id')}",
                    "title": item.get("job_title"),
                    "company": item.get("employer_name") or "Unknown",
                    "url": item.get("job_apply_link") or item.get("job_google_link"),
                    "location": ", ".join(
                        filter(
                            None,
                            [item.get("job_city"), item.get("job_state"), item.get("job_country")],
                        )
                    )
                    or "Various",
                    "description": (item.get("job_description") or "")[:5000],
                    "salary_min": item.get("job_min_salary"),
                    "salary_max": item.get("job_max_salary"),
                    "remote_type": "remote" if item.get("job_is_remote") else None,
                    "job_type": item.get("job_employment_type"),
                    "application_url": item.get("job_apply_link"),
                    "via": publisher,  # which source jsearch pulled it from
                }
            )
            if len(out) >= limit:
                break
        return out


_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(s: str) -> str:
    return _HTML_TAG_RE.sub(" ", s or "").strip()


# ---------- Scanner builder ----------


def _build_company_scanners(company_sources: Iterable[str] | None) -> list[SourceScanner]:
    """Build per-company scanners from tokens like 'greenhouse:airbnb', 'lever:netflix'."""
    out: list[SourceScanner] = []
    for raw in company_sources or []:
        if not raw or ":" not in raw:
            continue
        provider, token = raw.split(":", 1)
        provider = provider.strip().lower()
        token = token.strip()
        if not token:
            continue
        if provider == "greenhouse":
            out.append(GreenhouseScanner(token))
        elif provider == "lever":
            out.append(LeverScanner(token))
        elif provider == "ashby":
            out.append(AshbyScanner(token))
        elif provider in ("smartrecruiters", "sr"):
            out.append(SmartRecruitersScanner(token))
        else:
            logger.warning("unknown_company_source_provider", provider=provider, token=token)
    return out


def default_scanners(company_sources: Iterable[str] | None = None) -> list[SourceScanner]:
    """Build the default scanner list, conditionally including API-key-gated sources."""
    from src.config import get_settings

    s = get_settings()
    scanners: list[SourceScanner] = [
        RemoteOKScanner(),
        ArbeitnowScanner(),
        RemotiveScanner(),
    ]
    if s.adzuna_app_id and s.adzuna_app_key:
        scanners.append(AdzunaScanner(s.adzuna_app_id, s.adzuna_app_key))
    if s.rapidapi_key:
        scanners.append(JSearchScanner(s.rapidapi_key))
    scanners.extend(_build_company_scanners(company_sources))
    return scanners


class JobCrawlerService:
    def __init__(self, db: AsyncSession, scanners: Iterable[SourceScanner] | None = None):
        self.db = db
        self.scanners = list(scanners) if scanners is not None else default_scanners()
        self.rate_limiter = RateLimiter()

    async def crawl_all(
        self, queries: list[str], locations: list[str] | None = None, per_query_limit: int = 25
    ) -> tuple[list[Job], dict[str, int]]:
        results: list[Job] = []
        per_source: dict[str, int] = {s.source: 0 for s in self.scanners}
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
                            per_source[scanner.source] = per_source.get(scanner.source, 0) + 1
                            jobs_discovered_total.labels(source=scanner.source).inc()
        await self.db.flush()
        return results, per_source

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
