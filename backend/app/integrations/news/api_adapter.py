"""Licensed JSON news API adapter."""

import json
from datetime import UTC, datetime

from app.integrations.news.base import IngestedArticle, NewsAdapter
from app.integrations.news.normalizer import (
    canonicalize_url,
    compute_content_hash,
    heuristic_cefr_estimate,
    strip_html_tags,
)
from app.integrations.news.security import SafeHttpFetcher, UnsafeURLError, validate_url_syntax
from app.models.news import NewsSource


class LicensedAPINewsAdapter(NewsAdapter):
    """Fetches normalized JSON news items from a licensed provider endpoint."""

    def __init__(self, fetcher: SafeHttpFetcher | None = None) -> None:
        self.fetcher = fetcher or SafeHttpFetcher()

    def fetch_articles(self, source: NewsSource) -> list[IngestedArticle]:
        """Parse JSON list/envelope of permitted articles."""
        raw_bytes, _ = self.fetcher.fetch_bytes(
            source.feed_url,
            allowed_domains=source.allowed_domains or None,
        )
        payload = json.loads(raw_bytes.decode("utf-8"))
        raw_items = (
            payload
            if isinstance(payload, list)
            else payload.get("articles") or payload.get("items") or payload.get("results") or []
        )

        articles: list[IngestedArticle] = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            raw_url = str(item.get("url") or item.get("canonical_url") or "").strip()
            title = strip_html_tags(str(item.get("title") or ""))
            if not raw_url or not title:
                continue

            try:
                validate_url_syntax(raw_url, allowed_domains=source.allowed_domains or None)
            except UnsafeURLError:
                continue

            raw_desc = str(item.get("summary") or item.get("description") or "")
            summary = strip_html_tags(raw_desc)[:600]
            excerpt = strip_html_tags(
                str(item.get("excerpt") or item.get("permitted_excerpt") or summary)
            )[:1200]
            published_at: datetime | None = None
            raw_pub = item.get("published_at")
            if isinstance(raw_pub, str) and raw_pub.strip():
                try:
                    dt = datetime.fromisoformat(raw_pub.replace("Z", "+00:00"))
                    published_at = dt if dt.tzinfo else dt.replace(tzinfo=UTC)
                except ValueError:
                    published_at = None

            articles.append(
                IngestedArticle(
                    title=title[:500],
                    canonical_url=canonicalize_url(raw_url)[:1024],
                    summary=summary,
                    permitted_excerpt=excerpt,
                    author=strip_html_tags(str(item.get("author") or ""))[:255],
                    published_at=published_at,
                    content_hash=compute_content_hash(title, summary),
                    language=str(item.get("language") or "en")[:16],
                    estimated_cefr_level=heuristic_cefr_estimate(f"{title} {summary}"),
                )
            )
        return articles
