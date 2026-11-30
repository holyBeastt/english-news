"""Base interface and normalized data structure for news adapters."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from app.models.news import NewsSource


@dataclass(slots=True)
class IngestedArticle:
    """Normalized article metadata produced by a news adapter."""

    title: str
    canonical_url: str
    summary: str
    permitted_excerpt: str
    author: str
    published_at: datetime | None
    content_hash: str
    language: str = "en"
    estimated_cefr_level: str = "B1"


class NewsAdapter(ABC):
    """Abstract adapter interface for fetching news from a permitted source."""

    @abstractmethod
    def fetch_articles(self, source: NewsSource) -> list[IngestedArticle]:
        """Fetch and normalize articles from the configured source."""
