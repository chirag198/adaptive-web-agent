"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # Application
    environment: Literal["development", "test", "staging", "production"] = "development"
    debug: bool = True
    log_level: str = "INFO"
    secret_key: str = "change_me"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/adaptive_web_agent"
    sync_database_url: str = "postgresql://postgres:password@localhost:5432/adaptive_web_agent"
    db_pool_size: int = 20
    db_max_overflow: int = 10
    db_pool_timeout: int = 30

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 86400

    # Celery / Queue
    celery_broker_url: str = "amqp://guest:guest@localhost:5672//"
    celery_result_backend: str = "redis://localhost:6379/1"

    # Auth
    jwt_secret_key: str = "change_me_jwt"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    jwt_refresh_expiration_days: int = 30

    # AI / Anthropic
    anthropic_api_key: str = ""
    claude_model_haiku: str = "claude-3-haiku-20240307"
    claude_model_sonnet: str = "claude-3-5-sonnet-20241022"
    claude_model_opus: str = "claude-3-opus-20240229"

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    # Token optimization
    enable_local_inference: bool = True
    enable_response_cache: bool = True
    similarity_threshold: float = 0.85

    # Epic 6 — Job Discovery
    hunter_io_api_key: str = ""
    sendgrid_api_key: str = ""
    sendgrid_from_email: str = ""
    sendgrid_from_name: str = "Adaptive Web Agent"

    # External job APIs
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    rapidapi_key: str = ""  # for JSearch (LinkedIn/Indeed/Glassdoor aggregator)

    # Confidence thresholds
    autofill_confidence_threshold: int = 80
    verify_confidence_threshold: int = 50

    # CORS
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
