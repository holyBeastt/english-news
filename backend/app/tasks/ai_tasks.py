"""Celery tasks for asynchronous AI article adaptation."""

import uuid

from app.db.session import get_session_factory
from app.schemas.common import CEFRLevel
from app.services.ai_service import AIGenerationService
from app.tasks.celery_app import celery_app


@celery_app.task(
    name="app.tasks.ai_tasks.generate_article_version_task",
    bind=True,
    autoretry_for=(OSError,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def generate_article_version_task(
    _self: object,
    article_id: str,
    cefr_level: str,
    force_regenerate: bool = False,
) -> dict[str, str]:
    """Generate and persist a CEFR-adapted article version asynchronously."""
    session_factory = get_session_factory()
    with session_factory() as db:
        result = AIGenerationService(db).generate_or_get_version(
            article_id=uuid.UUID(article_id),
            cefr_level=CEFRLevel(cefr_level),
            force_regenerate=force_regenerate,
        )
        return {
            "version_id": str(result.id),
            "cefr_level": result.cefr_level.value,
            "status": result.generation_status,
        }
