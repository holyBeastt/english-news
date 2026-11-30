"""News ingestion orchestration service with deduplication and crawl job logging."""

import logging
import uuid

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.base import utc_now
from app.integrations.news.factory import get_news_adapter
from app.integrations.news.security import SafeHttpFetcher
from app.models.news import CrawlJob, NewsArticle
from app.repositories.news_repository import NewsRepository

logger = logging.getLogger(__name__)


class NewsIngestionService:
    """Fetches permitted news feeds, deduplicates articles, and logs crawl runs."""

    def __init__(self, db: Session, fetcher: SafeHttpFetcher | None = None) -> None:
        self.db = db
        self.news = NewsRepository(db)
        self.fetcher = fetcher

    def ingest_source(self, source_id: uuid.UUID) -> CrawlJob:
        """Ingest articles for a single configured news source."""
        source = self.news.get_source(source_id)
        if source is None:
            raise AppError(
                detail="News source not found.",
                code="news_source_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        job = CrawlJob(source_id=source.id, status="running", started_at=utc_now())
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)

        try:
            adapter = get_news_adapter(source.source_type, fetcher=self.fetcher)
            fetched = adapter.fetch_articles(source)
            job.items_fetched = len(fetched)

            seen_urls: set[str] = set()
            seen_hashes: set[str] = set()
            inserted = 0
            skipped = 0

            for item in fetched:
                if item.canonical_url in seen_urls or item.content_hash in seen_hashes:
                    skipped += 1
                    continue
                if self.news.get_article_by_url_or_hash(item.canonical_url, item.content_hash):
                    skipped += 1
                    continue

                seen_urls.add(item.canonical_url)
                seen_hashes.add(item.content_hash)
                article = NewsArticle(
                    source_id=source.id,
                    title=item.title,
                    canonical_url=item.canonical_url,
                    summary=item.summary,
                    permitted_excerpt=item.permitted_excerpt,
                    author=item.author,
                    published_at=item.published_at,
                    content_hash=item.content_hash,
                    language=item.language,
                    estimated_cefr_level=item.estimated_cefr_level,
                    suitability_status="approved",
                )
                self.db.add(article)
                inserted += 1

            now = utc_now()
            source.last_crawled_at = now
            job.items_inserted = inserted
            job.items_skipped_duplicate = skipped
            job.status = "completed"
            job.finished_at = now
            self.db.add(source)
            self.db.add(job)
            self.db.commit()
            self.db.refresh(job)
            return job
        except Exception as exc:
            self.db.rollback()
            logger.exception("Crawl failed for source %s", source_id)
            job.status = "failed"
            job.error_message = str(exc)[:1000]
            job.finished_at = utc_now()
            self.db.add(job)
            self.db.commit()
            self.db.refresh(job)
            return job
