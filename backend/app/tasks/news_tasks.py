"""Celery tasks for scheduled and on-demand news ingestion."""

import uuid

from app.db.session import get_session_factory
from app.repositories.news_repository import NewsRepository
from app.services.ingestion_service import NewsIngestionService
from app.tasks.celery_app import celery_app


@celery_app.task(
    name="app.tasks.news_tasks.ingest_source_task",
    bind=True,
    autoretry_for=(OSError,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def ingest_source_task(_self: object, source_id: str) -> dict[str, object]:
    """Ingest articles from a single news source asynchronously."""
    session_factory = get_session_factory()
    with session_factory() as db:
        job = NewsIngestionService(db).ingest_source(uuid.UUID(source_id))
        return {
            "job_id": str(job.id),
            "status": job.status,
            "items_inserted": job.items_inserted,
            "items_skipped_duplicate": job.items_skipped_duplicate,
        }


@celery_app.task(name="app.tasks.news_tasks.poll_enabled_sources_task")
def poll_enabled_sources_task() -> dict[str, int]:
    """Queue ingestion tasks for all enabled news sources."""
    session_factory = get_session_factory()
    with session_factory() as db:
        sources = NewsRepository(db).list_sources(enabled_only=True)
    for source in sources:
        ingest_source_task.delay(str(source.id))
    return {"queued_sources": len(sources)}
