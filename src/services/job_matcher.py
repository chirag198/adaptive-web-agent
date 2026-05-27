"""Job matcher — scores jobs 0-100 against a user profile.

Weights (per claude.md Epic 6 Story 6.2):
- Title:      30%
- Skills:     40%
- Location:   10%
- Experience: 10%
- Salary:     10%
"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.constants import MATCH_WEIGHTS
from src.models import Job, JobMatch, JobSearchCriteria, Profile
from src.services.local_inference import cosine_similarity, embed_text
from src.utils.helpers import extract_domain
from src.utils.metrics import jobs_matched_total


class JobMatcherService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def score_and_save(
        self, user_id: uuid.UUID, job_ids: list[uuid.UUID] | None = None
    ) -> list[JobMatch]:
        criteria = await self.db.scalar(
            select(JobSearchCriteria).where(
                JobSearchCriteria.user_id == user_id, JobSearchCriteria.is_active.is_(True)
            )
        )
        profile = await self.db.scalar(
            select(Profile).where(Profile.user_id == user_id, Profile.is_default.is_(True))
        )
        profile_data = (profile.profile_data or {}) if profile else {}

        # Synthesize criteria from resume if user hasn't set any — so matches
        # work out-of-the-box right after resume upload.
        if not criteria:
            resume_titles = profile_data.get("resume_titles") or []
            resume_skills = profile_data.get("resume_skills") or []
            if not resume_titles and not resume_skills:
                return []
            # Do NOT pass profile_id (not a valid JobSearchCriteria arg)
            criteria = JobSearchCriteria(
                user_id=user_id,
                name="Auto (from resume)",
                job_titles=resume_titles[:5] or ["Software Engineer"],
                keywords=resume_skills[:20],
                locations=["Remote"],
                remote_only=False,
                is_active=False,  # synthetic — don't persist as the user's criteria
            )

        skills = _extract_skills(profile_data)
        title_target = " ".join(criteria.job_titles)
        title_target_emb = embed_text(title_target) if title_target else None

        # Pick candidate jobs
        stmt = select(Job).where(Job.status == "active")
        if job_ids:
            stmt = stmt.where(Job.job_id.in_(job_ids))
        else:
            stmt = stmt.limit(500)
        jobs = list(await self.db.scalars(stmt))

        results: list[JobMatch] = []
        for job in jobs:
            scores = self._score(job, criteria, profile, skills, title_target_emb)
            existing = await self.db.scalar(
                select(JobMatch).where(JobMatch.job_id == job.job_id, JobMatch.user_id == user_id)
            )
            if existing:
                match = existing
                match.overall_score = scores["overall"]
                match.title_score = scores["title"]
                match.skills_score = scores["skills"]
                match.location_score = scores["location"]
                match.experience_score = scores["experience"]
                match.salary_score = scores["salary"]
                match.matched_skills = scores["matched_skills"]
                match.missing_skills = scores["missing_skills"]
                match.deal_breakers = scores["deal_breakers"]
            else:
                match = JobMatch(
                    job_id=job.job_id,
                    user_id=user_id,
                    profile_id=profile.profile_id if profile else None,
                    overall_score=scores["overall"],
                    title_score=scores["title"],
                    skills_score=scores["skills"],
                    location_score=scores["location"],
                    experience_score=scores["experience"],
                    salary_score=scores["salary"],
                    matched_skills=scores["matched_skills"],
                    missing_skills=scores["missing_skills"],
                    deal_breakers=scores["deal_breakers"],
                )
                self.db.add(match)
                jobs_matched_total.inc()
            results.append(match)
        await self.db.flush()
        return results

    def _score(
        self,
        job: Job,
        criteria: JobSearchCriteria,
        profile: Profile | None,
        user_skills: set[str],
        title_target_emb: list[float],
    ) -> dict:
        # Title — semantic similarity
        title_score = 0
        title_emb = (
            list(job.title_embedding) if job.title_embedding is not None else None
        )
        if title_emb and title_target_emb:
            title_score = int(max(0, cosine_similarity(title_emb, title_target_emb)) * 100)
        else:
            title_score = 50

        # Deal-breaker: excluded keywords in title → title_score = 0
        title_lower = job.title.lower()
        excluded = [k.lower() for k in (criteria.exclude_keywords or [])]
        deal_breakers: list[str] = []
        if any(k in title_lower for k in excluded):
            title_score = 0
            deal_breakers.append("excluded_keyword_in_title")

        # Skills
        required = {s.lower() for s in (job.tech_stack or [])} | {
            s.lower() for s in (job.requirements or [])
        }
        matched_skills = sorted(user_skills & required)
        missing_skills = sorted(required - user_skills)
        skills_score = int((len(matched_skills) / len(required)) * 100) if required else 50

        # Location
        location_score = self._location_score(job, criteria)

        # Experience: prefer resume YoE, fall back to profile field
        exp_years = (
            (profile.profile_data.get("resume_yoe") if profile else None)
            or (profile.profile_data.get("professional", {}).get("experience_years") if profile else None)
            or 0
        )
        exp_score = self._experience_score(job.experience_level, exp_years)

        # Salary
        salary_score = self._salary_score(job, criteria)

        overall = int(
            title_score * MATCH_WEIGHTS["title"]
            + skills_score * MATCH_WEIGHTS["skills"]
            + location_score * MATCH_WEIGHTS["location"]
            + exp_score * MATCH_WEIGHTS["experience"]
            + salary_score * MATCH_WEIGHTS["salary"]
        )

        return {
            "overall": max(0, min(100, overall)),
            "title": title_score,
            "skills": skills_score,
            "location": location_score,
            "experience": exp_score,
            "salary": salary_score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "deal_breakers": deal_breakers,
        }

    @staticmethod
    def _location_score(job: Job, criteria: JobSearchCriteria) -> int:
        if criteria.remote_only and (job.remote_type or "").lower() == "remote":
            return 100
        if not criteria.locations:
            return 50
        loc = (job.location or "").lower()
        for c in criteria.locations:
            if c.lower() in loc:
                return 100
            if c.lower() == "remote" and "remote" in loc:
                return 100
        return 0

    @staticmethod
    def _experience_score(level: str | None, years: int) -> int:
        bands = {"entry": (0, 2), "mid": (3, 5), "senior": (5, 10), "lead": (8, 15), "executive": (12, 99)}
        if not level or level not in bands:
            return 70
        low, high = bands[level]
        if low <= years <= high:
            return 100
        diff = min(abs(years - low), abs(years - high))
        return max(0, 100 - diff * 10)

    @staticmethod
    def _salary_score(job: Job, criteria: JobSearchCriteria) -> int:
        if not criteria.salary_min:
            return 70
        if not job.salary_min:
            return 50
        if job.salary_min >= criteria.salary_min:
            return 100
        return int((job.salary_min / criteria.salary_min) * 100)


def _extract_skills(profile_data: dict) -> set[str]:
    raw: list = list((profile_data.get("professional", {}) or {}).get("skills", []) or [])
    # Include resume-derived skills — these are the primary source post-upload
    raw.extend(profile_data.get("resume_skills") or [])
    return {str(s).lower().strip() for s in raw if s}
