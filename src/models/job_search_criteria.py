"""User job search criteria."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, uuid_pk


class JobSearchCriteria(Base):
    __tablename__ = "job_search_criteria"
    __table_args__ = (
        CheckConstraint(
            "auto_apply_threshold BETWEEN 0 AND 100", name="ck_auto_apply_threshold_range"
        ),
        CheckConstraint(
            "max_applications_per_day BETWEEN 1 AND 20", name="ck_max_apps_per_day_range"
        ),
    )

    criteria_id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    job_titles: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    keywords: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    exclude_keywords: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    locations: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    remote_only: Mapped[bool] = mapped_column(Boolean, default=False)

    experience_level: Mapped[str | None] = mapped_column(String(50))
    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_currency: Mapped[str] = mapped_column(String(10), default="USD")

    job_types: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    auto_apply_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_apply_threshold: Mapped[int] = mapped_column(Integer, default=85)
    send_outreach_emails: Mapped[bool] = mapped_column(Boolean, default=True)
    max_applications_per_day: Mapped[int] = mapped_column(Integer, default=10)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
