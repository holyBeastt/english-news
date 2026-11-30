"""News source, article metadata, adapted CEFR versions, and crawl job ORM models."""

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class NewsSource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Permitted RSS feed or licensed news API configuration."""

    __tablename__ = "news_sources"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    feed_url: Mapped[str] = mapped_column(String(1024), unique=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), default="rss", nullable=False)
    allowed_domains: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    attribution_text: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_crawled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    articles: Mapped[list["NewsArticle"]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
    )
    crawl_jobs: Mapped[list["CrawlJob"]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
    )


class NewsArticle(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Canonical article metadata and source attribution."""

    __tablename__ = "news_articles"
    __table_args__ = (Index("ix_news_articles_source_published", "source_id", "published_at"),)

    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("news_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(1024), unique=True, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    permitted_excerpt: Mapped[str] = mapped_column(Text, default="", nullable=False)
    author: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
        nullable=True,
    )
    content_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    estimated_cefr_level: Mapped[str | None] = mapped_column(String(4), index=True, nullable=True)
    suitability_status: Mapped[str] = mapped_column(
        String(32),
        default="approved",
        nullable=False,
    )

    source: Mapped[NewsSource] = relationship(back_populates="articles")
    versions: Mapped[list["ArticleVersion"]] = relationship(
        back_populates="article",
        cascade="all, delete-orphan",
    )


class ArticleVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """On-demand AI-adapted CEFR learning version of a news article."""

    __tablename__ = "article_versions"
    __table_args__ = (
        UniqueConstraint(
            "article_id",
            "cefr_level",
            "ai_model",
            "prompt_version",
            name="uq_article_version_cache_key",
        ),
    )

    article_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("news_articles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    cefr_level: Mapped[str] = mapped_column(String(4), index=True, nullable=False)
    adapted_title: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    short_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    adapted_content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    generation_status: Mapped[str] = mapped_column(
        String(32),
        default="pending",
        index=True,
        nullable=False,
    )
    ai_provider: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    ai_model: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    token_usage: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    article: Mapped[NewsArticle] = relationship(back_populates="versions")


class CrawlJob(UUIDPrimaryKeyMixin, Base):
    """Observability log for news ingestion runs."""

    __tablename__ = "crawl_jobs"
    __table_args__ = (Index("ix_crawl_jobs_source_started", "source_id", "started_at"),)

    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("news_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), default="running", nullable=False)
    items_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    items_inserted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    items_skipped_duplicate: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    source: Mapped[NewsSource] = relationship(back_populates="crawl_jobs")
