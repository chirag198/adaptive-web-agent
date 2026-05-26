"""Email outreach: Claude-generated personalized emails via SendGrid."""
from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.models import Application, Job, OutreachEmail, Profile, Recruiter
from src.services.llm import ClaudeClient
from src.utils.logging import get_logger
from src.utils.metrics import outreach_emails_sent_total

logger = get_logger(__name__)

OUTREACH_PROMPT = """You write authentic, concise cold emails for job applications.

CRITICAL: Personalized & genuine — never generic template.

Job:
- Position: {title} at {company}
- Top Requirements: {requirements}
- Description excerpt: {description}

Candidate:
- Name: {candidate_name}
- Current role: {current_role}
- Experience: {experience_years} years
- Top skills: {top_skills}
- Notable achievement: {achievement}

Recruiter:
- Name: {recruiter_name}
- Title: {recruiter_title}

Guidelines:
1. Subject: specific, intriguing, <50 chars
2. Opening: personal connection
3. Body: 2-3 concrete achievements relevant to requirements
4. Show knowledge of the company
5. CTA: short call this week?
6. Tone: warm, confident, no buzzwords
7. Length: 150-200 words

Return STRICT JSON:
{{"subject": "...", "body": "...", "confidence": 0-100}}
"""

FOLLOWUP_PROMPT_1 = """Generate a brief, polite follow-up email (under 100 words).

Context: I emailed {recruiter_name} 7 days ago about {title} at {company}.
- Be warm, not pushy
- One new relevant detail about why I'm a great fit
- Soft CTA

Return STRICT JSON: {{"subject": "...", "body": "..."}}
"""

FOLLOWUP_PROMPT_2 = """Generate a final follow-up email (under 80 words).

Context: 14 days since I applied to {title} at {company}. No response.
- Graceful, professional
- Provide additional value (interesting link, project)
- Leave door open
- Suggest LinkedIn connect as alternative

Return STRICT JSON: {{"subject": "...", "body": "..."}}
"""


class EmailOutreachService:
    def __init__(self, db: AsyncSession, llm: ClaudeClient | None = None):
        self.db = db
        self.llm = llm or ClaudeClient()

    async def generate_email(self, *, job: Job, profile: Profile, recruiter: Recruiter) -> dict:
        prof = profile.profile_data or {}
        professional = prof.get("professional", {})
        personal = prof.get("personal", {})
        prompt = OUTREACH_PROMPT.format(
            title=job.title,
            company=job.company,
            requirements=", ".join((job.requirements or [])[:5]) or "n/a",
            description=(job.description or "")[:500],
            candidate_name=f"{personal.get('first_name','')} {personal.get('last_name','')}".strip(),
            current_role=professional.get("title", "n/a"),
            experience_years=professional.get("experience_years", "n/a"),
            top_skills=", ".join(professional.get("skills", [])[:5]) or "n/a",
            achievement=professional.get("top_achievement", "n/a"),
            recruiter_name=recruiter.full_name or "Hiring Team",
            recruiter_title=recruiter.title or "Recruiter",
        )
        # Creative writing → Sonnet
        raw = await self.llm.complete(prompt, complexity="medium", max_tokens=800, use_cache=False)
        return _parse_json(raw, default={
            "subject": f"Interested in the {job.title} role at {job.company}",
            "body": raw[:1500],
            "confidence": 60,
        })

    async def send_outreach(
        self,
        *,
        application: Application,
        job: Job,
        profile: Profile,
        recruiter: Recruiter,
        is_followup: bool = False,
        followup_number: int = 0,
    ) -> OutreachEmail:
        if not recruiter.email:
            raise ValueError("Recruiter has no email")

        if is_followup and followup_number == 1:
            prompt = FOLLOWUP_PROMPT_1.format(
                recruiter_name=recruiter.full_name or "there",
                title=job.title,
                company=job.company,
            )
            raw = await self.llm.complete(prompt, complexity="simple", max_tokens=400, use_cache=False)
            content = _parse_json(raw, default={"subject": f"Following up: {job.title}", "body": raw[:1000]})
        elif is_followup and followup_number >= 2:
            prompt = FOLLOWUP_PROMPT_2.format(title=job.title, company=job.company)
            raw = await self.llm.complete(prompt, complexity="simple", max_tokens=400, use_cache=False)
            content = _parse_json(raw, default={"subject": f"Final note: {job.title}", "body": raw[:1000]})
        else:
            content = await self.generate_email(job=job, profile=profile, recruiter=recruiter)

        sendgrid_id = await self._send_via_sendgrid(
            to=recruiter.email, subject=content["subject"], body=content["body"]
        )

        email = OutreachEmail(
            application_id=application.application_id,
            recruiter_id=recruiter.recruiter_id,
            to_email=recruiter.email,
            subject=content["subject"],
            body=content["body"],
            sent_via="sendgrid",
            sendgrid_message_id=sendgrid_id,
            is_followup=is_followup,
            followup_number=followup_number,
            status="sent",
        )
        self.db.add(email)

        application.outreach_email_sent = True
        application.outreach_email_id = sendgrid_id
        if is_followup:
            application.follow_up_count = followup_number
            application.last_followup_at = datetime.now(UTC)

        recruiter.times_contacted += 1
        recruiter.last_contacted_at = datetime.now(UTC)

        outreach_emails_sent_total.inc()
        await self.db.flush()
        return email

    @staticmethod
    def schedule_followup(application: Application) -> datetime:
        days = 7 if application.follow_up_count == 0 else 14
        return datetime.now(UTC) + timedelta(days=days)

    async def _send_via_sendgrid(self, *, to: str, subject: str, body: str) -> str:
        if not settings.sendgrid_api_key:
            # Offline stub
            logger.info("sendgrid_stub_send", to=to, subject=subject)
            return f"stub-{uuid.uuid4().hex[:12]}"
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Mail

            message = Mail(
                from_email=(settings.sendgrid_from_email, settings.sendgrid_from_name),
                to_emails=to,
                subject=subject,
                plain_text_content=body,
            )
            sg = SendGridAPIClient(settings.sendgrid_api_key)
            response = sg.send(message)
            return response.headers.get("X-Message-Id", f"sg-{uuid.uuid4().hex[:12]}")
        except Exception as e:
            logger.error("sendgrid_send_failed", to=to, error=str(e))
            return f"failed-{uuid.uuid4().hex[:12]}"


def _parse_json(text: str, *, default: dict) -> dict:
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
    except (json.JSONDecodeError, ValueError):
        pass
    return default
