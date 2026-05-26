"""FastAPI dependencies."""
from __future__ import annotations

from typing import AsyncGenerator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_sessionmaker
from src.exceptions import AuthenticationError
from src.models import User
from src.utils.auth import decode_token


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    Session = get_sessionmaker()
    async with Session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    authorization: str | None = Header(default=None),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail={"code": "AUTH_001", "message": "Missing token"})
    token = authorization.split(None, 1)[1].strip()
    try:
        payload = decode_token(token, expected_type="access")
    except AuthenticationError as e:
        raise HTTPException(status_code=401, detail={"code": e.details.get("code", "AUTH_003"), "message": e.message})
    user = await db.get(User, payload["sub"])
    if not user or not user.is_active or user.deleted_at is not None:
        raise HTTPException(status_code=401, detail={"code": "AUTH_004", "message": "User not found"})
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail={"code": "AUTHZ_001", "message": "Admin only"})
    return user
