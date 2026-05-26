"""Job search routes (Epic 6)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user, get_db
from src.api.schemas import (
    ApplicationCreate,
    ApplicationOut,
    CrawlRequest,
    JobMatchOut,
    JobOut,
    JobSearchCriteriaCreate,
)
from src.models import Application, Job, JobMatch, JobSearchCriteria, User
from src.services.job_application import JobApplicationService
from src.services.job_crawler import JobCrawlerService
from src.services.job_matcher import JobMatcherService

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
    payload: CrawlRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    criteria = await db.scalar(
        select(JobSearchCriteria).where(
            JobSearchCriteria.user_id == user.user_id, JobSearchCriteria.is_active.is_(True)
        )
    )
    queries = payload.queries or (criteria.job_titles if criteria else ["Software Engineer"])
    locations = payload.locations or (criteria.locations if criteria else ["Remote"])
    jobs = await JobCrawlerService(db).crawl_all(queries, locations)
    matches = await JobMatcherService(db).score_and_save(user.user_id)
    return {
        "jobs_discovered": len(jobs),
        "jobs_matched": len(matches),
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
