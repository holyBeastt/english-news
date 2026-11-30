"""Factory resolving news source adapters by configured source_type."""

from app.integrations.news.api_adapter import LicensedAPINewsAdapter
from app.integrations.news.base import NewsAdapter
from app.integrations.news.rss_adapter import RSSNewsAdapter
from app.integrations.news.security import SafeHttpFetcher


def get_news_adapter(
    source_type: str,
    fetcher: SafeHttpFetcher | None = None,
) -> NewsAdapter:
    """Return the adapter implementation for a source_type ('rss' or 'api')."""
    normalized = source_type.strip().lower()
    if normalized == "rss":
        return RSSNewsAdapter(fetcher=fetcher)
    if normalized == "api":
        return LicensedAPINewsAdapter(fetcher=fetcher)
    raise ValueError(f"Unsupported news source type: {source_type!r}")
