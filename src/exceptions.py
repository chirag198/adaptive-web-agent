"""Custom exception hierarchy."""
from __future__ import annotations


class AppException(Exception):
    """Base exception."""

    code: str = "INTERNAL_003"
    status_code: int = 500

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(AppException):
    code = "RESOURCE_001"
    status_code = 404


class ConflictError(AppException):
    code = "RESOURCE_002"
    status_code = 409


class ValidationError(AppException):
    code = "VALIDATION_001"
    status_code = 422


class AuthenticationError(AppException):
    code = "AUTH_001"
    status_code = 401


class AuthorizationError(AppException):
    code = "AUTH_001"
    status_code = 403


class RateLimitError(AppException):
    code = "RATE_LIMIT_001"
    status_code = 429


class SessionError(AppException):
    code = "SESSION_002"
    status_code = 400


class ExternalAPIError(AppException):
    code = "INTERNAL_002"
    status_code = 502
