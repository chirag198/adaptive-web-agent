"""Application-wide constants."""
from __future__ import annotations

# Confidence
MIN_CONFIDENCE = 0
MAX_CONFIDENCE = 100

# Session statuses
SESSION_STATUSES = (
    "created",
    "initializing",
    "running",
    "paused",
    "completed",
    "failed",
    "cancelled",
)

# Application statuses
APPLICATION_STATUSES = (
    "applied",
    "screening",
    "phone_screen",
    "technical",
    "onsite",
    "offer",
    "accepted",
    "rejected",
)

# Job sources
JOB_SOURCES = (
    "linkedin",
    "indeed",
    "glassdoor",
    "monster",
    "dice",
    "angellist",
    "weworkremotely",
    "remote_co",
    "stackoverflow",
    "custom",
)

# Question categories
QUESTION_CATEGORIES = ("personal", "professional", "preferences", "account", "custom")

# Intervention reasons
INTERVENTION_REASONS = (
    "low_confidence",
    "no_match",
    "validation_error",
    "user_requested",
    "captcha_detected",
)

# Match-score weights (sum = 1.0)
MATCH_WEIGHTS = {
    "title": 0.30,
    "skills": 0.40,
    "location": 0.10,
    "experience": 0.10,
    "salary": 0.10,
}

# Rate limiting (per source)
JOB_CRAWL_DELAY_SECONDS = 2.0
