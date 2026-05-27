"""Job search routes (Epic 6)."""
from __future__ import annotations

import re
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user, get_db
from src.api.schemas import (
    ApplicationCreate,
    ApplicationOut,
    ApplicationStatusUpdate,
    CrawlRequest,
    JobImportRequest,
    JobMatchOut,
    JobOut,
    JobSearchCriteriaCreate,
)
from src.models import Application, Job, JobMatch, JobSearchCriteria, User
from src.services.job_application import JobApplicationService
from src.services.job_crawler import JobCrawlerService
from src.services.job_matcher import JobMatcherService
from src.services.local_inference import embed_text
from src.utils.helpers import extract_domain, job_fingerprint

router = APIRouter(prefix="/job-search", tags=["job-search"])


@router.post("/criteria", status_code=201)
async def set_criteria(
    payload: JobSearchCriteriaCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Deactivate previous active criteria
    existing = list(
        await db.scalars(
            select(JobSearchCriteria).where(
                JobSearchCriteria.user_id == user.user_id,
                JobSearchCriteria.is_active.is_(True),
            )
        )
    )
    for c in existing:
        c.is_active = False
    criteria = JobSearchCriteria(user_id=user.user_id, **payload.model_dump(), is_active=True)
    db.add(criteria)
    await db.flush()
    return {"criteria_id": str(criteria.criteria_id)}


@router.post("/crawl")
async def crawl(
    payload: CrawlRequest | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    payload = payload or CrawlRequest()
    criteria = await db.scalar(
        select(JobSearchCriteria).where(
            JobSearchCriteria.user_id == user.user_id, JobSearchCriteria.is_active.is_(True)
        )
    )

    # Load user's default profile once — needed for resume-derived queries
    # and company sources.
    from src.models import Profile

    default_profile = await db.scalar(
        select(Profile).where(
            Profile.user_id == user.user_id,
            Profile.is_default.is_(True),
            Profile.deleted_at.is_(None),
        )
    )
    profile_data = (default_profile.profile_data or {}) if default_profile else {}

    queries = payload.queries
    if not queries and criteria and criteria.job_titles:
        queries = list(criteria.job_titles)
    if not queries and profile_data.get("resume_skills"):
        # Smart fallback: derive queries from the parsed resume so users
        # don't have to enter keywords.
        from src.services.resume_parser import derive_search_queries

        queries = derive_search_queries(
            {
                "titles": profile_data.get("resume_titles") or [],
                "skills": profile_data.get("resume_skills") or [],
                "seniority": profile_data.get("resume_seniority"),
            }
        )
    if not queries:
        queries = ["Software Engineer"]

    locations = payload.locations or (criteria.locations if criteria else ["Remote"])

    # Pull company sources from request OR user's default profile.profile_data
    company_sources = payload.company_sources
    if company_sources is None:
        company_sources = profile_data.get("company_sources") or []

    from src.services.job_crawler import default_scanners

    scanners = default_scanners(company_sources)
    jobs, per_source = await JobCrawlerService(db, scanners=scanners).crawl_all(queries, locations)
    matches = await JobMatcherService(db).score_and_save(user.user_id)
    total_jobs = await db.scalar(select(func.count(Job.job_id)))
    return {
        "jobs_discovered": len(jobs),
        "jobs_matched": len(matches),
        "per_source": per_source,
        "jobs_total_in_db": int(total_jobs or 0),
        "queries_used": queries,
        "locations_used": locations,
    }


@router.get("/jobs", response_model=list[JobOut])
async def list_jobs(
    limit: int = 50,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return list(await db.scalars(select(Job).order_by(Job.discovered_at.desc()).limit(limit)))


@router.get("/matches", response_model=list[JobMatchOut])
async def list_matches(
    min_score: int = 70,
    limit: int = 50,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(JobMatch)
        .where(JobMatch.user_id == user.user_id, JobMatch.overall_score >= min_score)
        .order_by(JobMatch.overall_score.desc())
        .limit(limit)
    )
    return list(await db.scalars(stmt))


@router.post("/applications", response_model=dict)
async def apply(
    payload: ApplicationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await JobApplicationService(db).quick_apply(
        user_id=user.user_id,
        job_id=payload.job_id,
        profile_id=payload.profile_id,
        send_outreach_email=payload.send_outreach_email,
        preview_mode=payload.preview_mode,
    )


@router.get("/applications", response_model=list[ApplicationOut])
async def list_applications(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Application)
        .where(Application.user_id == user.user_id)
        .order_by(Application.applied_at.desc())
    )
    return list(await db.scalars(stmt))


@router.patch("/applications/{app_id}/status")
async def update_application_status(
    app_id: uuid.UUID,
    payload: ApplicationStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    app = await db.scalar(
        select(Application).where(
            Application.application_id == app_id, Application.user_id == user.user_id
        )
    )
    if not app:
        raise HTTPException(404, "Application not found")
    app.status = payload.status
    if payload.notes:
        app.interview_notes = payload.notes
    # Side effects per status
    if payload.status == "interview":
        app.interview_scheduled = True
    elif payload.status == "offer":
        app.offer_received = True
    return {"application_id": str(app.application_id), "status": app.status}


_OG_TITLE_RE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', re.I)
_OG_SITE_RE = re.compile(r'<meta[^>]+property=["\']og:site_name["\'][^>]+content=["\']([^"\']+)', re.I)
_OG_DESC_RE = re.compile(
    r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)', re.I
)
_TITLE_TAG_RE = re.compile(r"<title[^>]*>([^<]+)</title>", re.I)


async def _scrape_url(url: str) -> dict:
    """Best-effort metadata extraction from a job posting URL (no JS)."""
    out: dict = {}
    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=10.0,
            headers={"User-Agent": "Mozilla/5.0 (compatible; JobAssistant/1.0)"},
        ) as client:
            r = await client.get(url)
            if r.status_code >= 400:
                return out
            html = r.text[:200_000]
        if m := _OG_TITLE_RE.search(html):
            out["title"] = m.group(1).strip()
        elif m := _TITLE_TAG_RE.search(html):
            out["title"] = m.group(1).strip()
        if m := _OG_SITE_RE.search(html):
            out["company"] = m.group(1).strip()
        if m := _OG_DESC_RE.search(html):
            out["description"] = m.group(1).strip()
    except Exception:
        pass
    return out


@router.post("/jobs/import", response_model=JobOut, status_code=201)
async def import_job(
    payload: JobImportRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Import an external job posting by URL so the user can apply to it.

    Performs best-effort metadata scraping from <meta og:*> tags, then falls back
    to fields supplied in the request body.
    """
    scraped: dict = {}
    if payload.auto_scrape:
        scraped = await _scrape_url(payload.url)

    title = payload.title or scraped.get("title") or "Untitled position"
    company = payload.company or scraped.get("company") or extract_domain(payload.url) or "Unknown"
    description = payload.description or scraped.get("description")
    domain = extract_domain(payload.url) or ""
    source = domain.split(".")[0] if domain else "import"

    fp = job_fingerprint(payload.url, title, company)
    existing = await db.scalar(select(Job).where(Job.fingerprint == fp))
    if existing:
        return existing

    job = Job(
        source=source,
        url=payload.url,
        title=title,
        company=company,
        company_domain=domain,
        location=payload.location,
        salary_min=payload.salary_min,
        salary_max=payload.salary_max,
        description=description,
        tech_stack=payload.tech_stack,
        remote_type=payload.remote_type,
        application_url=payload.url,
        easy_apply=payload.easy_apply,
        fingerprint=fp,
        title_embedding=embed_text(title),
        description_embedding=embed_text(description or title),
    )
    db.add(job)
    await db.flush()
    # Score immediately for this user
    await JobMatcherService(db).score_and_save(user.user_id)
    return job
