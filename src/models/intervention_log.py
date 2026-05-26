"""Intervention log: every time a human is asked to step in."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, uuid_pk


class InterventionLog(Base):
    __tablename__ = "intervention_logs"

    log_id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("sessions.session_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("questions.question_id")
    )

    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[str | None] = mapped_column(String(50))
    suggested_answers: Mapped[list | None] = mapped_column(JSONB)

    user_response: Mapped[str | None] = mapped_column(Text)
    response_time_seconds: Mapped[int | None] = mapped_column(Integer)

    reason: Mapped[str | None] = mapped_column(String(100), index=True)
    original_confidence: Mapped[int | None] = mapped_column(Integer)

    was_learned: Mapped[bool] = mapped_column(Boolean, default=False)
    created_answer_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("answers.answer_id")
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
