"""Replayable action sequence."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String

from src.models.base import Base, uuid_pk


class ActionSequence(Base):
    __tablename__ = "action_sequences"
    __table_args__ = (
        CheckConstraint(
            "success_rate BETWEEN 0 AND 100", name="ck_action_sequence_success_rate_range"
        ),
    )

    sequence_id: Mapped[uuid.UUID] = uuid_pk()
    pattern_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("form_patterns.pattern_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("profiles.profile_id")
    )

    steps: Mapped[list] = mapped_column(JSONB, nullable=False)
    parameters: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    is_validated: Mapped[bool] = mapped_column(Boolean, default=False)

    success_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)
    average_duration_seconds: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deprecated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
