"""Prometheus metrics."""
from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

registry = CollectorRegistry()

# HTTP
http_requests_total = Counter(
    "http_requests_total",
    "HTTP requests",
    ["method", "path", "status"],
    registry=registry,
)
http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration",
    ["method", "path"],
    registry=registry,
)

# Sessions / Automation
sessions_started_total = Counter("sessions_started_total", "Sessions started", registry=registry)
sessions_completed_total = Counter(
    "sessions_completed_total", "Sessions completed", ["success"], registry=registry
)
fields_filled_total = Counter("fields_filled_total", "Form fields filled", registry=registry)
interventions_total = Counter("interventions_total", "Human interventions", registry=registry)

# Tokens
tokens_used_total = Counter("tokens_used_total", "LLM tokens used", ["model"], registry=registry)
tokens_saved_total = Counter(
    "tokens_saved_total", "Tokens saved by cache or local inference", ["source"], registry=registry
)

# Cache
cache_hits_total = Counter("cache_hits_total", "Cache hits", ["cache_type"], registry=registry)
cache_misses_total = Counter("cache_misses_total", "Cache misses", ["cache_type"], registry=registry)

# Jobs (Epic 6)
jobs_discovered_total = Counter(
    "jobs_discovered_total", "Jobs discovered", ["source"], registry=registry
)
jobs_matched_total = Counter("jobs_matched_total", "Jobs scored as matches", registry=registry)
applications_sent_total = Counter(
    "applications_sent_total", "Applications submitted", ["method"], registry=registry
)
outreach_emails_sent_total = Counter(
    "outreach_emails_sent_total", "Outreach emails sent", registry=registry
)

# Gauges
active_sessions = Gauge("active_sessions", "Currently active sessions", registry=registry)
