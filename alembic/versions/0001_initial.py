"""Initial schema — all 19 tables + extensions + indexes.

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-27
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Extensions
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # Use SQLAlchemy metadata to create everything (simpler + matches models exactly)
    from src.models import Base  # local import to avoid circulars at collection time

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)

    # Additional non-model indexes
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_questions_fulltext "
        "ON questions USING GIN(to_tsvector('english', question_text))"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_fulltext "
        "ON jobs USING GIN(to_tsvector('english', title || ' ' || coalesce(description, '')))"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_tech_stack ON jobs USING GIN(tech_stack)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_profiles_domains "
        "ON profiles USING GIN(associated_domains)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_questions_contexts ON questions USING GIN(contexts)"
    )
    # ivfflat vector indexes (require pgvector extension)
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_questions_embedding "
        "ON questions USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_title_embedding "
        "ON jobs USING ivfflat (title_embedding vector_cosine_ops) WITH (lists = 100)"
    )


def downgrade() -> None:
    from src.models import Base

    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
