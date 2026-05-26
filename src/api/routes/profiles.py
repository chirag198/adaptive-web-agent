"""Profiles router."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user, get_db
from src.api.schemas import ProfileCreate, ProfileOut, ProfileUpdate
from src.models import User
from src.services.profile import ProfileService

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.post("", response_model=ProfileOut, status_code=201)
async def create(
    payload: ProfileCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ProfileService(db).create(user.user_id, payload.model_dump())


@router.get("", response_model=list[ProfileOut])
async def list_profiles(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ProfileService(db).list_for_user(user.user_id)


@router.get("/{profile_id}", response_model=ProfileOut)
async def get_one(
    profile_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ProfileService(db).get(profile_id, user.user_id)


@router.patch("/{profile_id}", response_model=ProfileOut)
async def update(
    profile_id: uuid.UUID,
    payload: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ProfileService(db).update(
        profile_id, user.user_id, payload.model_dump(exclude_unset=True)
    )


@router.delete("/{profile_id}", status_code=204)
async def delete(
    profile_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await ProfileService(db).soft_delete(profile_id, user.user_id)
