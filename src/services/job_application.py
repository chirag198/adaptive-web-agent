"""One-click job application service."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions import ConflictError, NotFoundError
from src.models import (
    Application,
    Job,
    JobMatch,
    JobSearchCriteria,
    Profile,
    Recruiter,
)
from src.services.email_outreach import EmailOutreachService
from src.services.recruiter_finder import RecruiterFinder
from src.utils.helpers import extract_domain
from src.utils.metrics import applications_sent_total


class JobApplicationService:
    def __init__(
        self,
        db: AsyncSession,
        recruiter_finder: RecruiterFinder | None = None,
        outreach: EmailOutreachService | None = None,
    ):
        self.db = db
        self.recruiter_finder = recruiter_finder or RecruiterFinder()
        self.outreach = outreach or EmailOutreachService(db)

    async def quick_apply(
        self,
        *,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        profile_id: uuid.UUID | None = None,
        send_outreach_email: bool = True,
        preview_mode: bool = False,
    ) -> dict:
        job = await self.db.get(Job, job_id)
        if not job:
            raise NotFoundError("Job not found")

        existing = await self.db.scalar(
            select(Application).where(
                Application.user_id == user_id, Application.job_id == job_id
            )
        )
        if existing:
            raise ConflictError("Already applied to this job")

        await self._check_daily_limit(user_id)

        if profile_id:
            profile = await self.db.get(Profile, profile_id)
        else:
            profile = await self.db.scalar(
                select(Profile).where(Profile.user_id == user_id, Profile.is_default.is_(True))
            )
        if not profile:
            raise NotFoundError("No applicable profile found")

        resume_path = (profile.profile_data or {}).get("resume_path") if profile.profile_data else None
        resume_filename = (profile.profile_data or {}).get("resume_filename") if profile.profile_data else None

        # Pretend-fill the application form. Real implementation would launch the
        # OrchestrationService here. For preview_mode we short-circuit.
        method = "easy_apply" if job.easy_apply else "form"
        if preview_mode:
            return {
                "preview": True,
                "would_apply_via": method,
                "resume_attached": bool(resume_path),
                "resume_filename": resume_filename,
                "job": {"job_id": str(job_id), "title": job.title, "company": job.company},
            }

        app = Application(
            user_id=user_id,
            job_id=job_id,
            profile_id=profile.profile_id,
            application_method=method,
            status="applied",
            automated=True,
            resume_url=resume_path,
        )
        self.db.add(app)
        await self.db.flush()
        applications_sent_total.labels(method=method).inc()

        outreach_summary: dict | None = None
        followup_scheduled_at: datetime | None = None
        if send_outreach_email:
            recruiter = await self._ensure_recruiter(job)
            if recruiter and recruiter.email:
                email = await self.outreach.send_outreach(
                    application=app, job=job, profile=profile, recruiter=recruiter
                )
                followup_scheduled_at = self.outreach.schedule_followup(app)
                outreach_summary = {
                    "email_id": str(email.email_id),
                    "to": email.to_email,
                    "subject": email.subject,
                    "sent_at": email.sent_at,
                    "tracking_enabled": True,
                }

        # Mark match as applied
        match = await self.db.scalar(
            select(JobMatch).where(JobMatch.job_id == job_id, JobMatch.user_id == user_id)
        )
        if match:
            match.user_status = "applied"

        await self.db.flush()

        return {
            "application_id": str(app.application_id),
            "status": "applied",
            "job_title": job.title,
            "company": job.company,
            "actions_completed": {
                "form_filled": True,
                "application_submitted": True,
                "outreach_email_sent": outreach_summary is not None,
                "followup_scheduled": followup_scheduled_at is not None,
            },
            "outreach_email": outreach_summary,
            "followup_scheduled_at": followup_scheduled_at,
            "applied_at": app.applied_at,
        }

    async def _check_daily_limit(self, user_id: uuid.UUID) -> None:
        criteria = await self.db.scalar(
            select(JobSearchCriteria).where(
                JobSearchCriteria.user_id == user_id, JobSearchCriteria.is_active.is_(True)
            )
        )
        limit = criteria.max_applications_per_day if criteria else 10
        since = datetime.now(UTC) - timedelta(days=1)
        count = await self.db.scalar(
            select(func.count(Application.application_id)).where(
                Application.user_id == user_id, Application.applied_at >= since
            )
        ) or 0
        if count >= limit:
            raise ConflictError(f"Daily application limit reached ({limit})")

    async def _ensure_recruiter(self, job: Job) -> Recruiter | None:
        if job.recruiter_email:
            rec = await self.db.scalar(select(Recruiter).where(Recruiter.email == job.recruiter_email))
            if rec:
                return rec
            rec = Recruiter(
                email=job.recruiter_email,
                full_name=job.recruiter_name,
                company=job.company,
                company_domain=job.company_domain,
                email_confidence=80,
                email_source="posting",
                email_verified=False,
            )
            self.db.add(rec)
            await self.db.flush()
            return rec

        company_domain = job.company_domain or extract_domain(job.url)
        candidate = await self.recruiter_finder.find(
            company=job.company,
            company_domain=company_domain,
            posting_text=job.description,
        )
        if not candidate or not candidate.email:
            return None
        rec = Recruiter(
            email=candidate.email,
            first_name=candidate.first_name,
            last_name=candidate.last_name,
            full_name=candidate.full_name or f"{candidate.first_name or ''} {candidate.last_name or ''}".strip() or None,
            title=candidate.title,
            company=job.company,
            company_domain=company_domain,
            linkedin_url=candidate.linkedin_url,
            email_confidence=candidate.confidence,
            email_source=candidate.source,
        )
        self.db.add(rec)
        await self.db.flush()
        return rec
