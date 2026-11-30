"""Administrative news source, crawl job, AI cost, and audit log service."""

import uuid
from urllib.parse import urlparse

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.integrations.news.security import UnsafeURLError, validate_url_syntax
from app.models.news import ArticleVersion, CrawlJob, NewsSource
from app.repositories.audit_repository import AuditRepository
from app.repositories.news_repository import NewsRepository
from app.schemas.admin import (
    AIUsageSummaryResponse,
    NewsSourceCreateRequest,
    NewsSourceUpdateRequest,
)


class AdminService:
    """Manages permitted news sources, observability queries, and admin audit logs."""

    def __init__(self, db: Session) -> None:
        self.news = NewsRepository(db)
        self.audit = AuditRepository(db)

    def list_sources(self) -> list[NewsSource]:
        """List all configured news sources."""
        return self.news.list_sources(enabled_only=False)

    def create_source(
        self,
        *,
        actor_user_id: uuid.UUID,
        payload: NewsSourceCreateRequest,
    ) -> NewsSource:
        """Register a permitted news source and record an audit trail."""
        feed_url = str(payload.feed_url)
        parsed = urlparse(feed_url)
        domains = payload.allowed_domains or ([parsed.hostname] if parsed.hostname else [])
        try:
            validate_url_syntax(feed_url, allowed_domains=domains)
        except UnsafeURLError as exc:
            raise AppError(
                detail=str(exc),
                code="unsafe_source_url",
                status_code=status.HTTP_400_BAD_REQUEST,
            ) from exc
        if self.news.get_source_by_feed_url(feed_url) is not None:
            raise AppError(
                detail="A news source with this feed URL already exists.",
                code="duplicate_news_source",
                status_code=status.HTTP_409_CONFLICT,
            )
        source = self.news.create_source(
            name=payload.name,
            feed_url=feed_url,
            source_type=payload.source_type,
            allowed_domains=domains,
            attribution_text=payload.attribution_text or payload.name,
            enabled=payload.enabled,
        )
        self.audit.record(
            actor_user_id=actor_user_id,
            action="news_source.created",
            resource_type="news_source",
            resource_id=str(source.id),
            details={"name": source.name, "feed_url": source.feed_url},
        )
        return source

    def update_source(
        self,
        *,
        actor_user_id: uuid.UUID,
        source_id: uuid.UUID,
        payload: NewsSourceUpdateRequest,
    ) -> NewsSource:
        """Update news source settings and record an audit entry."""
        source = self.news.get_source(source_id)
        if source is None:
            raise AppError(
                detail="News source not found.",
                code="news_source_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if payload.name is not None:
            source.name = payload.name.strip()
        if payload.allowed_domains is not None:
            source.allowed_domains = [
                d.strip().lower() for d in payload.allowed_domains if d.strip()
            ]
        if payload.attribution_text is not None:
            source.attribution_text = payload.attribution_text.strip()
        if payload.enabled is not None:
            source.enabled = payload.enabled

        updated = self.news.save_source(source)
        self.audit.record(
            actor_user_id=actor_user_id,
            action="news_source.updated",
            resource_type="news_source",
            resource_id=str(updated.id),
            details={"enabled": updated.enabled, "name": updated.name},
        )
        return updated

    def delete_source(self, *, actor_user_id: uuid.UUID, source_id: uuid.UUID) -> None:
        """Delete a configured news source and record an audit entry."""
        source = self.news.get_source(source_id)
        if source is None:
            raise AppError(
                detail="News source not found.",
                code="news_source_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        name = source.name
        self.news.delete_source(source)
        self.audit.record(
            actor_user_id=actor_user_id,
            action="news_source.deleted",
            resource_type="news_source",
            resource_id=str(source_id),
            details={"name": name},
        )

    def list_crawl_jobs(self) -> list[CrawlJob]:
        """List recent crawl executions."""
        return self.news.list_crawl_jobs()

    def list_ai_failures(self) -> list[ArticleVersion]:
        """List failed AI processing attempts."""
        return self.news.list_ai_failures()

    def get_ai_usage_summary(self) -> AIUsageSummaryResponse:
        """Return aggregate AI usage and cost metrics."""
        completed, failed, total_tokens, total_cost = self.news.get_ai_usage_summary()
        return AIUsageSummaryResponse(
            total_versions_completed=completed,
            total_versions_failed=failed,
            total_tokens=total_tokens,
            total_estimated_cost_usd=round(total_cost, 6),
        )
