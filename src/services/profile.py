"""Profile CRUD + context-aware selection."""
from __future__ import annotations

import fnmatch
import re
import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions import ConflictError, NotFoundError
from src.models import Profile
from src.utils.helpers import extract_domain


class ProfileService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, user_id: uuid.UUID, data: dict) -> Profile:
        # uniqueness within user
        existing = await self.db.scalar(
            select(Profile).where(
                Profile.user_id == user_id,
                Profile.name == data["name"],
                Profile.deleted_at.is_(None),
            )
        )
        if existing:
            raise ConflictError("Profile name already exists for user")

        if data.get("is_default"):
            await self._clear_default(user_id)

        profile = Profile(user_id=user_id, **data)
        self.db.add(profile)
        await self.db.flush()
        return profile

    async def get(self, profile_id: uuid.UUID, user_id: uuid.UUID) -> Profile:
        profile = await self.db.get(Profile, profile_id)
        if not profile or profile.deleted_at is not None:
            raise NotFoundError("Profile not found")
        if profile.user_id != user_id:
            raise NotFoundError("Profile not found")
        return profile

    async def list_for_user(self, user_id: uuid.UUID, include_deleted: bool = False) -> list[Profile]:
        stmt = select(Profile).where(Profile.user_id == user_id)
        if not include_deleted:
            stmt = stmt.where(Profile.deleted_at.is_(None))
        stmt = stmt.order_by(Profile.is_default.desc(), Profile.created_at.desc())
        result = await self.db.scalars(stmt)
        return list(result)

    async def update(self, profile_id: uuid.UUID, user_id: uuid.UUID, data: dict) -> Profile:
        profile = await self.get(profile_id, user_id)
        if data.get("is_default") and not profile.is_default:
            await self._clear_default(user_id)
        for k, v in data.items():
            if hasattr(profile, k):
                setattr(profile, k, v)
        await self.db.flush()
        return profile

    async def soft_delete(self, profile_id: uuid.UUID, user_id: uuid.UUID) -> None:
        profile = await self.get(profile_id, user_id)
        if profile.is_default:
            raise ConflictError("Cannot delete default profile; set another as default first")
        from datetime import UTC, datetime

        profile.deleted_at = datetime.now(UTC)
        await self.db.flush()

    async def _clear_default(self, user_id: uuid.UUID) -> None:
        await self.db.execute(
            update(Profile)
            .where(Profile.user_id == user_id, Profile.is_default.is_(True))
            .values(is_default=False)
        )

    async def select_for_url(self, user_id: uuid.UUID, url: str) -> Profile | None:
        domain = extract_domain(url)
        profiles = await self.list_for_user(user_id)
        # 1) explicit domain match
        for p in profiles:
            for d in p.associated_domains or []:
                if fnmatch.fnmatch(domain, d) or d == domain:
                    return p
        # 2) regex patterns
        for p in profiles:
            for pat in p.domain_patterns or []:
                try:
                    if re.search(pat, domain):
                        return p
                except re.error:
                    continue
        # 3) default
        for p in profiles:
            if p.is_default:
                return p
        return profiles[0] if profiles else None
