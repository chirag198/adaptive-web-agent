"""Job-user match with detailed scoring."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, uuid_pk


class JobMatch(Base):
    __tablename__ = "job_matches"
    __table_args__ = (
        UniqueConstraint("job_id", "user_id", name="unique_job_user_match"),
        CheckConstraint("overall_score BETWEEN 0 AND 100", name="ck_match_overall_range"),
    )

    match_id: Mapped[uuid.UUID] = uuid_pk()
    job_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("jobs.job_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("profiles.profile_id")
    )

    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    title_score: Mapped[int | None] = mapped_column(Integer)
    skills_score: Mapped[int | None] = mapped_column(Integer)
    location_score: Mapped[int | None] = mapped_column(Integer)
    experience_score: Mapped[int | None] = mapped_column(Integer)
    salary_score: Mapped[int | None] = mapped_column(Integer)

    matched_skills: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    missing_skills: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    deal_breakers: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    user_status: Mapped[str] = mapped_column(String(50), default="new", index=True)

    matched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
