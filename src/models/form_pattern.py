"""Cached form structure."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, uuid_pk


class FormPattern(Base):
    __tablename__ = "form_patterns"
    __table_args__ = (
        CheckConstraint(
            "success_rate BETWEEN 0 AND 100", name="ck_form_pattern_success_rate_range"
        ),
    )

    pattern_id: Mapped[uuid.UUID] = uuid_pk()

    domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    url_pattern: Mapped[str] = mapped_column(Text, nullable=False)
    form_selector: Mapped[str | None] = mapped_column(String(500))

    structure_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    form_structure: Mapped[dict] = mapped_column(JSONB, nullable=False)

    version: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    deprecated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    success_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    last_successful_use_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.user_id")
    )
