"""Auth router."""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.schemas import (
    AuthResponse,
    LoginRequest,
    RefreshRequest,
    RefreshResponse,
    RegisterRequest,
)
from src.exceptions import AuthenticationError
from src.models import User
from src.utils.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=201)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    existing = await db.scalar(
        select(User).where(or_(User.email == payload.email, User.username == payload.username))
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail={"code": "RESOURCE_002", "message": "Email or username already exists"},
        )
    user = User(
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    await db.flush()

    # Auto-create a default profile so resume upload / company sources work
    # immediately without a separate setup step.
    from src.models import Profile

    db.add(
        Profile(
            user_id=user.user_id,
            name="Default",
            description="Default profile (auto-created)",
            profile_type="professional",
            is_default=True,
            profile_data={},
        )
    )
    await db.flush()
    access, expires = create_access_token(str(user.user_id))
    refresh = create_refresh_token(str(user.user_id))
    return AuthResponse(
        user_id=user.user_id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        subscription_tier=user.subscription_tier,
        created_at=user.created_at,
        access_token=access,
        refresh_token=refresh,
        token_expires_at=expires,
    )


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    user = await db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=401, detail={"code": "AUTH_001", "message": "Invalid credentials"}
        )
    if not user.is_active:
        raise HTTPException(
            status_code=403, detail={"code": "AUTHZ_002", "message": "Account inactive"}
        )
    user.last_login_at = datetime.now(UTC)
    access, expires = create_access_token(str(user.user_id))
    refresh = create_refresh_token(str(user.user_id))
    return AuthResponse(
        user_id=user.user_id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        subscription_tier=user.subscription_tier,
        created_at=user.created_at,
        access_token=access,
        refresh_token=refresh,
        token_expires_at=expires,
    )


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_token(payload: RefreshRequest) -> RefreshResponse:
    try:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
    except AuthenticationError as e:
        raise HTTPException(status_code=401, detail={"code": "AUTH_002", "message": e.message})
    access, expires = create_access_token(decoded["sub"])
    return RefreshResponse(access_token=access, token_expires_at=expires)
