"""Recruiter contact information."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, uuid_pk


class Recruiter(Base):
    __tablename__ = "recruiters"
    __table_args__ = (
        CheckConstraint(
            "email_confidence BETWEEN 0 AND 100", name="ck_recruiter_email_confidence_range"
        ),
    )

    recruiter_id: Mapped[uuid.UUID] = uuid_pk()

    first_name: Mapped[str | None] = mapped_column(String(100))
    last_name: Mapped[str | None] = mapped_column(String(100))
    full_name: Mapped[str | None] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(50))

    title: Mapped[str | None] = mapped_column(String(255))
    company: Mapped[str | None] = mapped_column(String(255), index=True)
    company_domain: Mapped[str | None] = mapped_column(String(255))
    linkedin_url: Mapped[str | None] = mapped_column(String(500))

    email_confidence: Mapped[int | None] = mapped_column(Integer)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    email_source: Mapped[str | None] = mapped_column(String(50))

    times_contacted: Mapped[int] = mapped_column(Integer, default=0)
    last_contacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    response_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
