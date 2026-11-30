"""Celery application configuration and Beat schedules."""

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "english_news",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.news_tasks", "app.tasks.ai_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "poll-enabled-news-sources": {
            "task": "app.tasks.news_tasks.poll_enabled_sources_task",
            "schedule": float(settings.news_poll_interval_seconds),
        }
    },
)


@celery_app.task(name="app.tasks.ping")
def ping() -> str:
    """Simple task verifying worker execution."""
    return "pong"
