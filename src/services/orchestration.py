"""Session orchestration: end-to-end automation workflow."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.exceptions import NotFoundError
from src.models import Session as SessionModel
from src.models import SessionEvent
from src.services.cache import CacheService
from src.services.intelligence import IntelligenceService
from src.utils.helpers import extract_domain
from src.utils.logging import get_logger
from src.utils.metrics import (
    interventions_total,
    sessions_completed_total,
    sessions_started_total,
)

logger = get_logger(__name__)


class OrchestrationService:
    """High-level workflow controller. Owns the lifecycle of a session."""

    def __init__(self, db: AsyncSession, cache: CacheService | None = None):
        self.db = db
        self.cache = cache or CacheService()
        self.intelligence = IntelligenceService(db, cache=self.cache)

    async def create_session(
        self,
        *,
        user_id: uuid.UUID,
        target_url: str,
        profile_id: uuid.UUID | None = None,
        session_type: str = "form_fill",
        options: dict[str, Any] | None = None,
    ) -> SessionModel:
        opts = options or {}
        viewport = opts.get("viewport") or {}
        session = SessionModel(
            user_id=user_id,
            profile_id=profile_id,
            target_url=target_url,
            domain=extract_domain(target_url),
            session_type=session_type,
            status="created",
            viewport_width=viewport.get("width", 1920),
            viewport_height=viewport.get("height", 1080),
        )
        self.db.add(session)
        await self.db.flush()
        sessions_started_total.inc()
        return session

    async def get_session(self, session_id: uuid.UUID, user_id: uuid.UUID) -> SessionModel:
        session = await self.db.get(SessionModel, session_id)
        if not session or session.user_id != user_id:
            raise NotFoundError("Session not found")
        return session

    async def update_status(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        action: str,
    ) -> SessionModel:
        session = await self.get_session(session_id, user_id)
        transitions = {
            "pause": ("running", "paused"),
            "resume": ("paused", "running"),
            "cancel": (None, "cancelled"),
        }
        if action not in transitions:
            raise NotFoundError(f"Invalid action: {action}")
        expected, target = transitions[action]
        if expected and session.status != expected:
            raise NotFoundError(f"Cannot {action} session in status '{session.status}'")
        session.status = target
        if target == "cancelled":
            session.completed_at = datetime.now(UTC)
        await self.db.flush()
        return session

    async def log_event(
        self,
        session_id: uuid.UUID,
        event_type: str,
        event_data: dict,
        *,
        duration_ms: int | None = None,
        success: bool = True,
        error_message: str | None = None,
    ) -> SessionEvent:
        event = SessionEvent(
            session_id=session_id,
            event_type=event_type,
            event_data=event_data,
            duration_ms=duration_ms,
            success=success,
            error_message=error_message,
        )
        self.db.add(event)
        await self.db.flush()
        return event

    async def handle_field(
        self,
        *,
        session: SessionModel,
        question_text: str,
        profile_id: uuid.UUID,
        context: str | None = None,
    ) -> dict[str, Any]:
        """For a given form field, decide: autofill, verify, or intervene."""
        match = await self.intelligence.find_answer(
            question_text=question_text,
            profile_id=profile_id,
            context=context,
            domain=session.domain,
            user_id=session.user_id,
        )
        recommended = match["recommended"]
        confidence = recommended.confidence_score if recommended else 0

        if confidence >= settings.autofill_confidence_threshold:
            decision = "autofill"
        elif confidence >= settings.verify_confidence_threshold:
            decision = "verify"
        else:
            decision = "intervene"

        if decision == "intervene":
            interventions_total.inc()
            session.intervention_count += 1
            await self.intelligence.record_intervention(
                session_id=session.session_id,
                user_id=session.user_id,
                question_id=match["question"].question_id,
                question_text=question_text,
                reason="low_confidence" if recommended else "no_match",
                context=context,
                original_confidence=confidence,
            )

        return {
            "decision": decision,
            "confidence": confidence,
            "answer": recommended.answer_text if recommended else None,
            "answer_id": str(recommended.answer_id) if recommended else None,
            "question_id": str(match["question"].question_id),
        }

    async def complete_session(
        self,
        session: SessionModel,
        *,
        success: bool,
        error_message: str | None = None,
        final_url: str | None = None,
    ) -> SessionModel:
        session.status = "completed" if success else "failed"
        session.success = success
        session.error_message = error_message
        session.final_url = final_url
        session.completed_at = datetime.now(UTC)
        if session.started_at:
            session.duration_seconds = int(
                (session.completed_at - session.started_at).total_seconds()
            )
        sessions_completed_total.labels(success=str(success).lower()).inc()
        await self.db.flush()
        return session

    async def save_checkpoint(self, session: SessionModel, data: dict) -> None:
        session.checkpoint_data = data
        await self.db.flush()
