"""Celery tasks: job crawl, scoring, auto-apply, follow-ups."""
from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from src.database import db_session
from src.models import (
    Application,
    Job,
    JobMatch,
    JobSearchCampaign,
    JobSearchCriteria,
    Profile,
    Recruiter,
    User,
)
from src.services.email_outreach import EmailOutreachService
from src.services.job_application import JobApplicationService
from src.services.job_crawler import JobCrawlerService
from src.services.job_matcher import JobMatcherService
from src.utils.logging import get_logger
from src.workers.celery_app import celery_app

logger = get_logger(__name__)


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro) if asyncio.get_event_loop().is_running() else asyncio.run(coro)


@celery_app.task(name="src.workers.tasks.crawl_jobs_for_user")
def crawl_jobs_for_user(user_id: str) -> dict:
    return _run(_crawl_jobs_for_user(user_id))


async def _crawl_jobs_for_user(user_id: str) -> dict:
    async with db_session() as db:
        criteria = await db.scalar(
            select(JobSearchCriteria).where(
                JobSearchCriteria.user_id == user_id, JobSearchCriteria.is_active.is_(True)
            )
        )
        if not criteria:
            return {"user_id": user_id, "jobs_discovered": 0, "jobs_matched": 0}
        crawler = JobCrawlerService(db)
        jobs, _per_source = await crawler.crawl_all(criteria.job_titles, criteria.locations)
        matcher = JobMatcherService(db)
        matches = await matcher.score_and_save(criteria.user_id)
        criteria.last_run_at = datetime.now(UTC)
        return {"user_id": user_id, "jobs_discovered": len(jobs), "jobs_matched": len(matches)}


@celery_app.task(name="src.workers.tasks.crawl_jobs_for_all_users")
def crawl_jobs_for_all_users() -> dict:
    return _run(_crawl_jobs_for_all_users())


async def _crawl_jobs_for_all_users() -> dict:
    async with db_session() as db:
        users = list(await db.scalars(select(User).where(User.is_active.is_(True))))
    total_jobs = 0
    for u in users:
        result = await _crawl_jobs_for_user(str(u.user_id))
        total_jobs += result.get("jobs_discovered", 0)
    return {"users": len(users), "total_jobs": total_jobs}


@celery_app.task(name="src.workers.tasks.auto_apply_for_all_users")
def auto_apply_for_all_users() -> dict:
    return _run(_auto_apply_for_all_users())


async def _auto_apply_for_all_users() -> dict:
    applied = 0
    async with db_session() as db:
        criteria_list = list(
            await db.scalars(
                select(JobSearchCriteria).where(
                    JobSearchCriteria.is_active.is_(True),
                    JobSearchCriteria.auto_apply_enabled.is_(True),
                )
            )
        )
        svc = JobApplicationService(db)
        for c in criteria_list:
            matches = list(
                await db.scalars(
                    select(JobMatch).where(
                        JobMatch.user_id == c.user_id,
                        JobMatch.overall_score >= c.auto_apply_threshold,
                        JobMatch.user_status == "new",
                    ).limit(c.max_applications_per_day)
                )
            )
            for m in matches:
                try:
                    await svc.quick_apply(
                        user_id=c.user_id,
                        job_id=m.job_id,
                        send_outreach_email=c.send_outreach_emails,
                    )
                    applied += 1
                except Exception as e:
                    logger.warning("auto_apply_failed", job_id=str(m.job_id), error=str(e))
    return {"applied": applied}


@celery_app.task(name="src.workers.tasks.send_pending_followups")
def send_pending_followups() -> dict:
    return _run(_send_pending_followups())


async def _send_pending_followups() -> dict:
    sent = 0
    async with db_session() as db:
        now = datetime.now(UTC)
        # First follow-up: 7 days after applied, no response, follow_up_count = 0
        first_cutoff = now - timedelta(days=7)
        # Second: 14 days, follow_up_count = 1
        second_cutoff = now - timedelta(days=14)

        first_round = list(
            await db.scalars(
                select(Application).where(
                    Application.outreach_email_sent.is_(True),
                    Application.company_responded.is_(False),
                    Application.follow_up_count == 0,
                    Application.applied_at <= first_cutoff,
                ).limit(50)
            )
        )
        second_round = list(
            await db.scalars(
                select(Application).where(
                    Application.outreach_email_sent.is_(True),
                    Application.company_responded.is_(False),
                    Application.follow_up_count == 1,
                    Application.last_followup_at <= second_cutoff,
                ).limit(50)
            )
        )

        outreach = EmailOutreachService(db)
        for app, n in [(a, 1) for a in first_round] + [(a, 2) for a in second_round]:
            job = await db.get(Job, app.job_id)
            profile = await db.get(Profile, app.profile_id) if app.profile_id else None
            recruiter = None
            if profile and job:
                recruiter = await db.scalar(
                    select(Recruiter).where(Recruiter.company == job.company).limit(1)
                )
            if not (job and profile and recruiter and recruiter.email):
                continue
            try:
                await outreach.send_outreach(
                    application=app,
                    job=job,
                    profile=profile,
                    recruiter=recruiter,
                    is_followup=True,
                    followup_number=n,
                )
                sent += 1
            except Exception as e:
                logger.warning("followup_failed", app_id=str(app.application_id), error=str(e))
    return {"followups_sent": sent}
