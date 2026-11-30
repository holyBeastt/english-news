"""RSS/Atom feed ingestion adapter built on feedparser and SafeHttpFetcher."""

import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import feedparser

from app.integrations.news.base import IngestedArticle, NewsAdapter
from app.integrations.news.normalizer import (
    canonicalize_url,
    compute_content_hash,
    heuristic_cefr_estimate,
    strip_html_tags,
)
from app.integrations.news.security import SafeHttpFetcher, UnsafeURLError, validate_url_syntax
from app.models.news import NewsSource


def _parse_entry_datetime(entry: dict[str, object]) -> datetime | None:
    published_parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if isinstance(published_parsed, time.struct_time):
        return datetime.fromtimestamp(time.mktime(published_parsed), tz=UTC)
    raw_date = entry.get("published") or entry.get("updated")
    if isinstance(raw_date, str) and raw_date.strip():
        try:
            dt = parsedate_to_datetime(raw_date)
            return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
        except (TypeError, ValueError):
            return None
    return None


class RSSNewsAdapter(NewsAdapter):
    """Fetches and normalizes RSS/Atom entries from permitted publishers."""

    def __init__(self, fetcher: SafeHttpFetcher | None = None) -> None:
        self.fetcher = fetcher or SafeHttpFetcher()

    def fetch_articles(self, source: NewsSource) -> list[IngestedArticle]:
        """Download feed safely and convert entries into IngestedArticle items."""
        raw_bytes, _ = self.fetcher.fetch_bytes(
            source.feed_url,
            allowed_domains=source.allowed_domains or None,
        )
        parsed = feedparser.parse(raw_bytes)
        articles: list[IngestedArticle] = []

        for entry in parsed.entries:
            raw_link = str(entry.get("link") or "").strip()
            raw_title = strip_html_tags(str(entry.get("title") or ""))
            if not raw_link or not raw_title:
                continue

            try:
                validate_url_syntax(raw_link, allowed_domains=source.allowed_domains or None)
            except UnsafeURLError:
                continue

            canonical = canonicalize_url(raw_link)
            raw_summary = strip_html_tags(
                str(entry.get("summary") or entry.get("description") or "")
            )
            summary = raw_summary[:600]
            excerpt = raw_summary[:1200]
            author = strip_html_tags(str(entry.get("author") or ""))[:255]
            published_at = _parse_entry_datetime(entry)
            content_hash = compute_content_hash(raw_title, summary)

            articles.append(
                IngestedArticle(
                    title=raw_title[:500],
                    canonical_url=canonical[:1024],
                    summary=summary,
                    permitted_excerpt=excerpt,
                    author=author,
                    published_at=published_at,
                    content_hash=content_hash,
                    estimated_cefr_level=heuristic_cefr_estimate(f"{raw_title} {summary}"),
                )
            )
        return articles
