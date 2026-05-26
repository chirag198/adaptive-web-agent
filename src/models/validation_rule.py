"""Validation rules learned from form errors."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, uuid_pk


class ValidationRule(Base):
    __tablename__ = "validation_rules"
    __table_args__ = (
        CheckConstraint("confidence BETWEEN 0 AND 100", name="ck_validation_rule_confidence_range"),
    )

    rule_id: Mapped[uuid.UUID] = uuid_pk()

    domain: Mapped[str | None] = mapped_column(String(255), index=True)
    field_name: Mapped[str | None] = mapped_column(String(255))
    field_type: Mapped[str | None] = mapped_column(String(50), index=True)

    validation_type: Mapped[str | None] = mapped_column(String(50))
    validation_pattern: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)

    valid_examples: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    invalid_examples: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    learned_from_domain: Mapped[str | None] = mapped_column(String(255))
    confidence: Mapped[int] = mapped_column(Integer, default=50)
    application_count: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
