"""News sources, articles, adapted versions, and crawl jobs repository."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.news import ArticleVersion, CrawlJob, NewsArticle, NewsSource


class NewsRepository:
    """Data access helpers for news ingestion and article retrieval."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_sources(self, enabled_only: bool = False) -> list[NewsSource]:
        """List configured news sources ordered by name."""
        stmt = select(NewsSource).order_by(NewsSource.name.asc())
        if enabled_only:
            stmt = stmt.where(NewsSource.enabled.is_(True))
        return list(self.db.scalars(stmt).all())

    def get_source(self, source_id: uuid.UUID) -> NewsSource | None:
        """Fetch a news source by ID."""
        return self.db.get(NewsSource, source_id)

    def get_source_by_feed_url(self, feed_url: str) -> NewsSource | None:
        """Fetch a news source by feed URL."""
        return self.db.scalar(select(NewsSource).where(NewsSource.feed_url == feed_url))

    def create_source(
        self,
        *,
        name: str,
        feed_url: str,
        source_type: str,
        allowed_domains: list[str],
        attribution_text: str,
        enabled: bool,
    ) -> NewsSource:
        """Create and commit a news source."""
        source = NewsSource(
            name=name.strip(),
            feed_url=feed_url,
            source_type=source_type,
            allowed_domains=[d.strip().lower() for d in allowed_domains if d.strip()],
            attribution_text=attribution_text.strip(),
            enabled=enabled,
        )
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def save_source(self, source: NewsSource) -> NewsSource:
        """Commit updates to an existing news source."""
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def delete_source(self, source: NewsSource) -> None:
        """Delete a configured news source."""
        self.db.delete(source)
        self.db.commit()

    def list_articles(
        self,
        *,
        cefr_level: str | None = None,
        source_id: uuid.UUID | None = None,
        query: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[NewsArticle], int]:
        """Return paginated approved articles matching optional filters."""
        base_stmt = select(NewsArticle).where(NewsArticle.suitability_status == "approved")
        if cefr_level:
            base_stmt = base_stmt.where(NewsArticle.estimated_cefr_level == cefr_level)
        if source_id:
            base_stmt = base_stmt.where(NewsArticle.source_id == source_id)
        if query:
            pattern = f"%{query.strip()}%"
            base_stmt = base_stmt.where(
                or_(
                    NewsArticle.title.ilike(pattern),
                    NewsArticle.summary.ilike(pattern),
                )
            )

        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int(self.db.scalar(count_stmt) or 0)

        items_stmt = (
            base_stmt.options(
                selectinload(NewsArticle.source),
                selectinload(NewsArticle.versions),
            )
            .order_by(NewsArticle.published_at.desc().nullslast(), NewsArticle.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(items_stmt).all())
        return items, total

    def get_article(self, article_id: uuid.UUID) -> NewsArticle | None:
        """Fetch an article with source and adapted versions."""
        stmt = (
            select(NewsArticle)
            .options(selectinload(NewsArticle.source), selectinload(NewsArticle.versions))
            .where(NewsArticle.id == article_id)
        )
        return self.db.scalar(stmt)

    def get_article_by_url_or_hash(
        self,
        canonical_url: str,
        content_hash: str,
    ) -> NewsArticle | None:
        """Check whether an article already exists by canonical URL or content hash."""
        stmt = select(NewsArticle).where(
            or_(
                NewsArticle.canonical_url == canonical_url,
                NewsArticle.content_hash == content_hash,
            )
        )
        return self.db.scalar(stmt)

    def get_cached_version(
        self,
        article_id: uuid.UUID,
        cefr_level: str,
        ai_model: str | None = None,
        prompt_version: str | None = None,
    ) -> ArticleVersion | None:
        """Retrieve a cached completed article version matching cache keys."""
        stmt = (
            select(ArticleVersion)
            .where(
                ArticleVersion.article_id == article_id,
                ArticleVersion.cefr_level == cefr_level,
                ArticleVersion.generation_status == "completed",
            )
            .order_by(ArticleVersion.generated_at.desc().nullslast())
        )
        if ai_model:
            stmt = stmt.where(ArticleVersion.ai_model == ai_model)
        if prompt_version:
            stmt = stmt.where(ArticleVersion.prompt_version == prompt_version)
        return self.db.scalar(stmt)

    def get_version_by_id(self, version_id: uuid.UUID) -> ArticleVersion | None:
        """Fetch an adapted version by primary key."""
        return self.db.get(ArticleVersion, version_id)

    def list_crawl_jobs(self, limit: int = 50) -> list[CrawlJob]:
        """List recent crawl jobs ordered by most recent first."""
        stmt = select(CrawlJob).order_by(CrawlJob.started_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def list_ai_failures(self, limit: int = 50) -> list[ArticleVersion]:
        """List failed AI adaptation jobs."""
        stmt = (
            select(ArticleVersion)
            .where(ArticleVersion.generation_status == "failed")
            .order_by(ArticleVersion.updated_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def get_ai_usage_summary(self) -> tuple[int, int, int, float]:
        """Aggregate completed count, failed count, total tokens, and total cost."""
        completed = int(
            self.db.scalar(
                select(func.count(ArticleVersion.id)).where(
                    ArticleVersion.generation_status == "completed"
                )
            )
            or 0
        )
        failed = int(
            self.db.scalar(
                select(func.count(ArticleVersion.id)).where(
                    ArticleVersion.generation_status == "failed"
                )
            )
            or 0
        )
        total_tokens = int(
            self.db.scalar(select(func.coalesce(func.sum(ArticleVersion.token_usage), 0))) or 0
        )
        total_cost = float(
            self.db.scalar(select(func.coalesce(func.sum(ArticleVersion.estimated_cost_usd), 0.0)))
            or 0.0
        )
        return completed, failed, total_tokens, total_cost
