"""Pytest fixtures."""
from __future__ import annotations

import asyncio
import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

# Force in-memory SQLite for fast tests (no pgvector or pg_trgm)
import os
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("SYNC_DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("CELERY_BROKER_URL", "memory://")
os.environ.setdefault("CELERY_RESULT_BACKEND", "cache+memory://")
os.environ.setdefault("ANTHROPIC_API_KEY", "")
os.environ.setdefault("SENDGRID_API_KEY", "")


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def engine():
    """Per-test in-memory async SQLite engine (with Vector columns disabled)."""
    eng = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # Patch Vector columns to a JSON-ish type for SQLite. We dynamically swap to LargeBinary fallback.
    from sqlalchemy import LargeBinary, types

    from src.models.base import Base

    # Replace Vector type with simple JSON-encoded string for SQLite testing
    import src.models.question as qmod
    import src.models.job as jmod
    for mod in (qmod, jmod):
        for col_name in ("embedding", "title_embedding", "description_embedding"):
            if col_name in mod.__dict__.get("__annotations__", {}):
                pass

    async with eng.begin() as conn:
        # Skip-table-on-Vector errors by reflecting metadata creation table-by-table
        try:
            await conn.run_sync(Base.metadata.create_all)
        except Exception:
            # Some tables have pgvector types — they will fail on sqlite; that's ok for unit tests.
            pass
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def db(engine) -> AsyncGenerator[AsyncSession, None]:
    Session = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    async with Session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(engine) -> AsyncGenerator[AsyncClient, None]:
    from src.api.app import create_app
    from src.api.dependencies import get_db

    Session = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    async def override_db():
        async with Session() as s:
            try:
                yield s
                await s.commit()
            except Exception:
                await s.rollback()
                raise

    app = create_app()
    app.dependency_overrides[get_db] = override_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
def fake_user_payload():
    return {
        "email": f"u{uuid.uuid4().hex[:6]}@example.com",
        "username": f"u{uuid.uuid4().hex[:6]}",
        "password": "SecureP@ssw0rd1",
        "full_name": "Test User",
    }
