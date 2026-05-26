"""Outreach email tracking."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, uuid_pk


class OutreachEmail(Base):
    __tablename__ = "outreach_emails"

    email_id: Mapped[uuid.UUID] = uuid_pk()
    application_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("applications.application_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    recruiter_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("recruiters.recruiter_id")
    )

    to_email: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    sent_via: Mapped[str] = mapped_column(String(50), default="sendgrid")
    sendgrid_message_id: Mapped[str | None] = mapped_column(String(255))

    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    opened: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    clicked: Mapped[bool] = mapped_column(Boolean, default=False)
    clicked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    replied: Mapped[bool] = mapped_column(Boolean, default=False)
    replied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    is_followup: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    followup_number: Mapped[int] = mapped_column(Integer, default=0)
    original_email_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("outreach_emails.email_id")
    )

    status: Mapped[str] = mapped_column(String(50), default="sent", index=True)
    bounce_reason: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
