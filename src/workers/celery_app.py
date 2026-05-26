"""Celery app and Beat schedule."""
from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from src.config import settings

celery_app = Celery(
    "adaptive_web_agent",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["src.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=2,
    task_default_queue="default",
)

celery_app.conf.beat_schedule = {
    "crawl-jobs-daily": {
        "task": "src.workers.tasks.crawl_jobs_for_all_users",
        "schedule": crontab(hour=9, minute=0),
    },
    "send-followups-daily": {
        "task": "src.workers.tasks.send_pending_followups",
        "schedule": crontab(hour=10, minute=0),
    },
    "auto-apply-hourly": {
        "task": "src.workers.tasks.auto_apply_for_all_users",
        "schedule": crontab(minute=0),
    },
}
