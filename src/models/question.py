"""Question knowledge-base model with vector embedding."""
from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.config import settings
from src.models.base import Base, uuid_pk


class Question(Base):
    __tablename__ = "questions"

    question_id: Mapped[uuid.UUID] = uuid_pk()

    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False, index=True)

    # sentence-transformers dim (384) for cost-free local embeddings
    embedding: Mapped[list[float] | None] = mapped_column(Vector(settings.embedding_dimension))

    category: Mapped[str | None] = mapped_column(String(100), index=True)
    subcategory: Mapped[str | None] = mapped_column(String(100))
    field_type: Mapped[str | None] = mapped_column(String(50))

    known_variations: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    contexts: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    language: Mapped[str] = mapped_column(String(10), default="en")

    use_count: Mapped[int] = mapped_column(Integer, default=0)
    intervention_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.user_id")
    )
