"""Pydantic schemas — request/response shapes for the API."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ---------- Auth ----------

class RegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_expires_at: datetime


class AuthResponse(BaseModel):
    user_id: uuid.UUID
    email: str
    username: str
    full_name: str | None = None
    subscription_tier: str
    created_at: datetime
    access_token: str
    refresh_token: str
    token_expires_at: datetime


class RefreshResponse(BaseModel):
    access_token: str
    token_expires_at: datetime


# ---------- User ----------

class UserOut(ORMBase):
    user_id: uuid.UUID
    email: str
    username: str
    full_name: str | None = None
    is_active: bool
    is_verified: bool
    subscription_tier: str
    monthly_token_limit: int
    monthly_tokens_used: int
    created_at: datetime


# ---------- Profile ----------

class ProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    profile_type: str = "custom"
    is_default: bool = False
    associated_domains: list[str] | None = None
    domain_patterns: list[str] | None = None
    profile_data: dict[str, Any] = Field(default_factory=dict)
    color: str | None = None
    icon: str | None = None
    parent_profile_id: uuid.UUID | None = None


class ProfileUpdate(BaseModel):
    name: str | None = None
    is_default: bool | None = None
    associated_domains: list[str] | None = None
    domain_patterns: list[str] | None = None
    profile_data: dict[str, Any] | None = None
    color: str | None = None
    icon: str | None = None


class ProfileOut(ORMBase):
    profile_id: uuid.UUID
    user_id: uuid.UUID
    name: str
    profile_type: str
    is_default: bool
    associated_domains: list[str] | None = None
    domain_patterns: list[str] | None = None
    profile_data: dict[str, Any] | None = None
    created_at: datetime


# ---------- Sessions ----------

class SessionCreate(BaseModel):
    target_url: str
    profile_id: uuid.UUID | None = None
    session_type: str = "form_fill"
    options: dict[str, Any] | None = None


class SessionOut(ORMBase):
    session_id: uuid.UUID
    user_id: uuid.UUID
    profile_id: uuid.UUID | None = None
    target_url: str
    domain: str | None = None
    session_type: str
    status: str
    fields_total: int
    fields_completed: int
    fields_failed: int
    intervention_count: int
    tokens_used: int
    cache_hits: int
    api_calls_made: int
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_seconds: int | None = None
    success: bool | None = None


class SessionAction(BaseModel):
    action: Literal["pause", "resume", "cancel"]


# ---------- Intelligence ----------

class FindAnswerRequest(BaseModel):
    question_text: str
    profile_id: uuid.UUID
    context: str | None = None
    domain: str | None = None


class FindAnswerResponse(BaseModel):
    question_id: uuid.UUID
    similarity: float
    recommended: dict | None = None
    alternatives: list[dict] = []


class CorrectionRequest(BaseModel):
    question_id: uuid.UUID
    original_answer_id: uuid.UUID | None = None
    corrected_answer_text: str
    profile_id: uuid.UUID
    context: str | None = None
    session_id: uuid.UUID | None = None


# ---------- Questions & Answers ----------

class QuestionOut(ORMBase):
    question_id: uuid.UUID
    question_text: str
    normalized_text: str
    category: str | None = None
    use_count: int
    intervention_count: int
    created_at: datetime


class AnswerOut(ORMBase):
    answer_id: uuid.UUID
    question_id: uuid.UUID
    profile_id: uuid.UUID
    answer_text: str
    context: str | None = None
    confidence_score: int
    successful_uses: int
    correction_count: int
    is_validated: bool
    created_at: datetime


class AnswerCreate(BaseModel):
    question_id: uuid.UUID
    profile_id: uuid.UUID
    answer_text: str
    context: str | None = None
    confidence_score: int = 50


# ---------- Job Search (Epic 6) ----------

class JobOut(ORMBase):
    job_id: uuid.UUID
    source: str
    url: str
    title: str
    company: str
    location: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    remote_type: str | None = None
    easy_apply: bool
    discovered_at: datetime


class JobMatchOut(ORMBase):
    match_id: uuid.UUID
    job_id: uuid.UUID
    overall_score: int
    title_score: int
    skills_score: int
    location_score: int
    experience_score: int
    salary_score: int
    matched_skills: list[str] | None = None
    missing_skills: list[str] | None = None
    deal_breakers: list[str] | None = None
    user_status: str
    matched_at: datetime


class JobSearchCriteriaCreate(BaseModel):
    job_titles: list[str]
    keywords: list[str] | None = None
    exclude_keywords: list[str] | None = None
    locations: list[str]
    remote_only: bool = False
    experience_level: str | None = None
    salary_min: int | None = None
    job_types: list[str] | None = None
    auto_apply_enabled: bool = False
    auto_apply_threshold: int = 85
    send_outreach_emails: bool = True
    max_applications_per_day: int = 10


class CrawlRequest(BaseModel):
    queries: list[str] | None = None
    locations: list[str] | None = None
    company_sources: list[str] | None = None  # e.g. ['greenhouse:airbnb', 'lever:netflix']


class JobImportRequest(BaseModel):
    url: str
    title: str | None = None
    company: str | None = None
    location: str | None = None
    description: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    remote_type: str | None = None
    tech_stack: list[str] | None = None
    easy_apply: bool = False
    auto_scrape: bool = True


class ApplicationCreate(BaseModel):
    job_id: uuid.UUID
    profile_id: uuid.UUID | None = None
    send_outreach_email: bool = True
    preview_mode: bool = False


class ApplicationStatusUpdate(BaseModel):
    status: Literal[
        "applied", "screening", "interview", "offer", "accepted", "rejected", "withdrawn"
    ]
    notes: str | None = None


class ApplicationOut(ORMBase):
    application_id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID
    status: str
    application_method: str
    automated: bool
    outreach_email_sent: bool
    follow_up_count: int
    applied_at: datetime


# ---------- Errors ----------

class ErrorResponse(BaseModel):
    error: dict[str, Any]
