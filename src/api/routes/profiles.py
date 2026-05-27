"""Profiles router."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user, get_db
from src.api.schemas import ProfileCreate, ProfileOut, ProfileUpdate
from src.models import Profile, User
from src.services.profile import ProfileService

router = APIRouter(prefix="/profiles", tags=["profiles"])

_RESUME_DIR = Path(os.getenv("RESUME_STORAGE_DIR", "./storage/resumes"))
_RESUME_DIR.mkdir(parents=True, exist_ok=True)
_ALLOWED_RESUME_TYPES = {
    "application/pdf": ".pdf",
    "application/msword": ".doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "text/plain": ".txt",
}
_MAX_RESUME_BYTES = 10 * 1024 * 1024  # 10 MB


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


# ---------- Resume management (on default profile) ----------


async def _get_default_profile(db: AsyncSession, user_id: uuid.UUID) -> Profile:
    profile = await db.scalar(
        select(Profile).where(
            Profile.user_id == user_id,
            Profile.is_default.is_(True),
            Profile.deleted_at.is_(None),
        )
    )
    if not profile:
        # Fallback to most recent
        profile = await db.scalar(
            select(Profile)
            .where(Profile.user_id == user_id, Profile.deleted_at.is_(None))
            .order_by(Profile.created_at.desc())
            .limit(1)
        )
    if not profile:
        # Auto-create one — this only happens for legacy accounts predating
        # the registration auto-create.
        profile = Profile(
            user_id=user_id,
            name="Default",
            description="Default profile (auto-created)",
            profile_type="professional",
            is_default=True,
            profile_data={},
        )
        db.add(profile)
        await db.flush()
    return profile


@router.get("/me/resume")
async def get_resume_meta(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await _get_default_profile(db, user.user_id)
    data = profile.profile_data or {}
    if not data.get("resume_path"):
        return {"has_resume": False}
    return {
        "has_resume": True,
        "filename": data.get("resume_filename"),
        "content_type": data.get("resume_content_type"),
        "uploaded_at": data.get("resume_uploaded_at"),
        "size_bytes": data.get("resume_size_bytes"),
        "parsed": {
            "skills": data.get("resume_skills") or [],
            "titles": data.get("resume_titles") or [],
            "yoe": data.get("resume_yoe"),
            "seniority": data.get("resume_seniority"),
            "summary": data.get("resume_summary") or "",
        },
    }


@router.post("/me/resume/analyze")
async def analyze_resume(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Re-parse the user's existing resume (for legacy uploads or after parser updates)."""
    from sqlalchemy.orm.attributes import flag_modified

    from src.services.resume_parser import extract_text, parse_resume

    profile = await _get_default_profile(db, user.user_id)
    data = dict(profile.profile_data or {})
    path = data.get("resume_path")
    if not path or not Path(path).exists():
        raise HTTPException(404, "No resume uploaded")
    raw = extract_text(path, content_type=data.get("resume_content_type"))
    parsed = parse_resume(raw)
    data.update(
        {
            "resume_skills": parsed["skills"],
            "resume_titles": parsed["titles"],
            "resume_yoe": parsed["yoe"],
            "resume_seniority": parsed["seniority"],
            "resume_summary": parsed["summary"],
            "resume_text": parsed["text"],
        }
    )
    profile.profile_data = data
    flag_modified(profile, "profile_data")
    await db.flush()
    return {
        "skills": parsed["skills"],
        "titles": parsed["titles"],
        "yoe": parsed["yoe"],
        "seniority": parsed["seniority"],
        "summary": parsed["summary"],
    }


@router.get("/me/resume/download")
async def download_resume(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await _get_default_profile(db, user.user_id)
    data = profile.profile_data or {}
    path = data.get("resume_path")
    if not path or not Path(path).exists():
        raise HTTPException(404, "No resume uploaded")
    return FileResponse(
        path,
        media_type=data.get("resume_content_type") or "application/octet-stream",
        filename=data.get("resume_filename") or "resume",
    )


@router.post("/me/resume")
async def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if file.content_type not in _ALLOWED_RESUME_TYPES:
        raise HTTPException(
            415,
            f"Unsupported file type {file.content_type}. Allowed: PDF, DOC, DOCX, TXT.",
        )
    contents = await file.read()
    if len(contents) > _MAX_RESUME_BYTES:
        raise HTTPException(413, "Resume exceeds 10 MB limit")
    if not contents:
        raise HTTPException(400, "Empty file")

    profile = await _get_default_profile(db, user.user_id)
    ext = _ALLOWED_RESUME_TYPES[file.content_type]
    user_dir = _RESUME_DIR / str(user.user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    dest = user_dir / f"resume{ext}"
    # Remove any prior variants with different extensions
    for prior in user_dir.glob("resume.*"):
        if prior != dest:
            try:
                prior.unlink()
            except OSError:
                pass
    dest.write_bytes(contents)

    from datetime import UTC, datetime

    # Parse resume → skills/titles/YoE/seniority for smart matching
    from src.services.resume_parser import extract_text, parse_resume

    raw_text = extract_text(dest, content_type=file.content_type)
    parsed = parse_resume(raw_text)

    data = dict(profile.profile_data or {})
    data.update(
        {
            "resume_path": str(dest),
            "resume_filename": file.filename or f"resume{ext}",
            "resume_content_type": file.content_type,
            "resume_uploaded_at": datetime.now(UTC).isoformat(),
            "resume_size_bytes": len(contents),
            "resume_skills": parsed["skills"],
            "resume_titles": parsed["titles"],
            "resume_yoe": parsed["yoe"],
            "resume_seniority": parsed["seniority"],
            "resume_summary": parsed["summary"],
            "resume_text": parsed["text"],
        }
    )
    profile.profile_data = data
    # SQLAlchemy needs explicit notification for JSONB mutation
    from sqlalchemy.orm.attributes import flag_modified

    flag_modified(profile, "profile_data")
    await db.flush()

    return {
        "has_resume": True,
        "filename": data["resume_filename"],
        "content_type": data["resume_content_type"],
        "uploaded_at": data["resume_uploaded_at"],
        "size_bytes": data["resume_size_bytes"],
        "parsed": {
            "skills": parsed["skills"],
            "titles": parsed["titles"],
            "yoe": parsed["yoe"],
            "seniority": parsed["seniority"],
            "summary": parsed["summary"],
        },
    }


@router.delete("/me/resume", status_code=204)
async def delete_resume(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await _get_default_profile(db, user.user_id)
    data = dict(profile.profile_data or {})
    path = data.get("resume_path")
    if path:
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            pass
    for key in ("resume_path", "resume_filename", "resume_content_type", "resume_uploaded_at", "resume_size_bytes"):
        data.pop(key, None)
    profile.profile_data = data
    from sqlalchemy.orm.attributes import flag_modified

    flag_modified(profile, "profile_data")
    await db.flush()


# ---------- Company career sources (per-user list) ----------


@router.get("/me/company-sources")
async def get_company_sources(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await _get_default_profile(db, user.user_id)
    data = profile.profile_data or {}
    return {"company_sources": data.get("company_sources") or []}


@router.put("/me/company-sources")
async def set_company_sources(
    payload: dict,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    raw = payload.get("company_sources") or []
    if not isinstance(raw, list):
        raise HTTPException(400, "company_sources must be a list of strings")
    allowed = {"greenhouse", "lever", "ashby", "smartrecruiters", "sr"}
    cleaned: list[str] = []
    for item in raw:
        if not isinstance(item, str) or ":" not in item:
            continue
        provider, token = item.split(":", 1)
        provider = provider.strip().lower()
        token = token.strip()
        if provider in allowed and token:
            cleaned.append(f"{provider}:{token}")
    profile = await _get_default_profile(db, user.user_id)
    data = dict(profile.profile_data or {})
    data["company_sources"] = cleaned
    profile.profile_data = data
    from sqlalchemy.orm.attributes import flag_modified

    flag_modified(profile, "profile_data")
    await db.flush()
    return {"company_sources": cleaned}
