"""Sessions router."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user, get_db
from src.api.schemas import SessionAction, SessionCreate, SessionOut
from src.models import User
from src.services.orchestration import OrchestrationService

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionOut, status_code=201)
async def create_session(
    payload: SessionCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await OrchestrationService(db).create_session(
        user_id=user.user_id,
        target_url=payload.target_url,
        profile_id=payload.profile_id,
        session_type=payload.session_type,
        options=payload.options,
    )


@router.get("/{session_id}", response_model=SessionOut)
async def get_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await OrchestrationService(db).get_session(session_id, user.user_id)


@router.post("/{session_id}/control", response_model=SessionOut)
async def control(
    session_id: uuid.UUID,
    payload: SessionAction,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await OrchestrationService(db).update_status(session_id, user.user_id, payload.action)
