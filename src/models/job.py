"""Job listing model (Epic 6)."""
from __future__ import annotations

import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, Date, DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from src.config import settings
from src.models.base import Base, uuid_pk


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (UniqueConstraint("source", "external_id", name="unique_job_per_source"),)

    job_id: Mapped[uuid.UUID] = uuid_pk()

    external_id: Mapped[str | None] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    company_domain: Mapped[str | None] = mapped_column(String(255))
    location: Mapped[str | None] = mapped_column(String(255), index=True)
    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_max: Mapped[int | None] = mapped_column(Integer)
    salary_currency: Mapped[str] = mapped_column(String(10), default="USD")

    description: Mapped[str | None] = mapped_column(Text)
    requirements: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    responsibilities: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    benefits: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    tech_stack: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    job_type: Mapped[str | None] = mapped_column(String(50))
    experience_level: Mapped[str | None] = mapped_column(String(50))
    remote_type: Mapped[str | None] = mapped_column(String(50))
    industry: Mapped[str | None] = mapped_column(String(100))
    company_size: Mapped[str | None] = mapped_column(String(50))

    recruiter_name: Mapped[str | None] = mapped_column(String(255))
    recruiter_email: Mapped[str | None] = mapped_column(String(255))
    recruiter_phone: Mapped[str | None] = mapped_column(String(50))
    recruiter_linkedin: Mapped[str | None] = mapped_column(String(500))

    application_url: Mapped[str | None] = mapped_column(Text)
    application_deadline: Mapped[date | None] = mapped_column(Date)
    easy_apply: Mapped[bool] = mapped_column(Boolean, default=False)

    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    fingerprint: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)

    status: Mapped[str] = mapped_column(String(50), default="active", index=True)

    raw_html: Mapped[str | None] = mapped_column(Text)

    title_embedding: Mapped[list[float] | None] = mapped_column(Vector(settings.embedding_dimension))
    description_embedding: Mapped[list[float] | None] = mapped_column(
        Vector(settings.embedding_dimension)
    )
