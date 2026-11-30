"""News feed, article detail, and on-demand CEFR generation endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.v1.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.schemas.common import CEFRLevel, PaginatedResponse
from app.schemas.news import (
    ArticleVersionDetailResponse,
    GenerateArticleVersionRequest,
    NewsArticleDetailResponse,
    NewsArticleListItem,
)
from app.services.ai_service import AIGenerationService
from app.services.news_service import NewsService

router = APIRouter()


def _ai_rate_limit(request: Request, current_user: CurrentUser) -> None:
    settings = get_settings()
    client_host = request.client.host if request.client else "unknown"
    rate_limiter.check(
        f"ai:{current_user.id}:{client_host}",
        max_requests=settings.rate_limit_ai_per_minute,
        window_seconds=60,
    )


@router.get("/news", response_model=PaginatedResponse[NewsArticleListItem])
def list_news(
    db: DbSession,
    cefr_level: Annotated[CEFRLevel | None, Query()] = None,
    source_id: Annotated[uuid.UUID | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=120)] = None,
    page: Annotated[int, Query(ge=1, le=500)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> PaginatedResponse[NewsArticleListItem]:
    """List and filter ingested news articles."""
    return NewsService(db).list_news(
        cefr_level=cefr_level,
        source_id=source_id,
        query=q,
        page=page,
        page_size=page_size,
    )


@router.get("/articles/{article_id}", response_model=NewsArticleDetailResponse)
def get_article(
    article_id: uuid.UUID,
    db: DbSession,
) -> NewsArticleDetailResponse:
    """Return canonical article metadata and available CEFR versions."""
    return NewsService(db).get_article_detail(article_id)


@router.get(
    "/articles/{article_id}/versions/{cefr_level}",
    response_model=ArticleVersionDetailResponse,
)
def get_article_version(
    article_id: uuid.UUID,
    cefr_level: CEFRLevel,
    db: DbSession,
) -> ArticleVersionDetailResponse:
    """Return a cached learner-adapted article version."""
    return NewsService(db).get_article_version(article_id, cefr_level)


@router.post(
    "/articles/{article_id}/generate",
    response_model=ArticleVersionDetailResponse,
    dependencies=[Depends(_ai_rate_limit)],
)
def generate_article_version(
    article_id: uuid.UUID,
    payload: GenerateArticleVersionRequest,
    _current_user: CurrentUser,
    db: DbSession,
) -> ArticleVersionDetailResponse:
    """Generate (or return cached) CEFR-adapted learning material for an article."""
    return AIGenerationService(db).generate_or_get_version(
        article_id=article_id,
        cefr_level=payload.cefr_level,
        force_regenerate=payload.force_regenerate,
    )
