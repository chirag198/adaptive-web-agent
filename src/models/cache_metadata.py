"""Cache metadata for analytics and TTL management."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class CacheMetadata(Base):
    __tablename__ = "cache_metadata"

    cache_key: Mapped[str] = mapped_column(String(255), primary_key=True)
    cache_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    domain: Mapped[str | None] = mapped_column(String(255), index=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer)

    hit_count: Mapped[int] = mapped_column(Integer, default=0)
    miss_count: Mapped[int] = mapped_column(Integer, default=0)
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invalidated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
