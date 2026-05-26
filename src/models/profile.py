"""Profile (persona) model."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin, uuid_pk

if TYPE_CHECKING:
    from src.models.user import User


class Profile(Base, TimestampMixin):
    __tablename__ = "profiles"

    profile_id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String)
    profile_type: Mapped[str] = mapped_column(String(50), default="custom")

    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    parent_profile_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("profiles.profile_id")
    )

    associated_domains: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    domain_patterns: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    profile_data: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")

    color: Mapped[str | None] = mapped_column(String(7))
    icon: Mapped[str | None] = mapped_column(String(50))

    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship("User", back_populates="profiles", foreign_keys=[user_id])
