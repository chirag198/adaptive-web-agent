"""Job application tracking."""
from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, uuid_pk


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("user_id", "job_id", name="unique_user_job_application"),)

    application_id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("jobs.job_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("profiles.profile_id")
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("sessions.session_id")
    )

    application_method: Mapped[str | None] = mapped_column(String(50))
    automated: Mapped[bool] = mapped_column(Boolean, default=True)

    status: Mapped[str] = mapped_column(String(50), default="applied", index=True)

    resume_url: Mapped[str | None] = mapped_column(Text)
    cover_letter_url: Mapped[str | None] = mapped_column(Text)
    portfolio_url: Mapped[str | None] = mapped_column(Text)

    outreach_email_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    outreach_email_id: Mapped[str | None] = mapped_column(String(255))
    follow_up_count: Mapped[int] = mapped_column(Integer, default=0)
    last_followup_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    company_responded: Mapped[bool] = mapped_column(Boolean, default=False)
    response_received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    response_type: Mapped[str | None] = mapped_column(String(50))

    interview_scheduled: Mapped[bool] = mapped_column(Boolean, default=False)
    interview_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    interview_type: Mapped[str | None] = mapped_column(String(50))
    interview_notes: Mapped[str | None] = mapped_column(Text)

    offer_received: Mapped[bool] = mapped_column(Boolean, default=False)
    offer_amount: Mapped[int | None] = mapped_column(Integer)
    offer_currency: Mapped[str | None] = mapped_column(String(10))
    offer_deadline: Mapped[date | None] = mapped_column(Date)

    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
