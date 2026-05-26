"""User account model."""
from __future__ import annotations

import uuid
from datetime import datetime, date
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin, uuid_pk

if TYPE_CHECKING:
    from src.models.profile import Profile
    from src.models.session import Session as SessionModel


class User(Base, TimestampMixin):
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255))

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    subscription_tier: Mapped[str] = mapped_column(String(50), default="free")
    monthly_token_limit: Mapped[int] = mapped_column(Integer, default=100_000)
    monthly_tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    token_reset_date: Mapped[date | None] = mapped_column(Date)

    default_profile_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True))
    settings: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")

    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    profiles: Mapped[list["Profile"]] = relationship(
        "Profile", back_populates="user", cascade="all, delete-orphan", foreign_keys="Profile.user_id"
    )
    sessions: Mapped[list["SessionModel"]] = relationship(
        "Session", back_populates="user", cascade="all, delete-orphan"
    )
