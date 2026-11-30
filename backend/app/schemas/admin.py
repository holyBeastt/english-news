"""Administrative source configuration, crawl job, AI failure, and audit schemas."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class NewsSourceCreateRequest(BaseModel):
    """Payload to register a permitted news source."""

    name: str = Field(min_length=2, max_length=160)
    feed_url: HttpUrl
    source_type: str = Field(default="rss", pattern="^(rss|api)$")
    allowed_domains: list[str] = Field(default_factory=list, max_length=20)
    attribution_text: str = Field(default="", max_length=255)
    enabled: bool = True


class NewsSourceUpdateRequest(BaseModel):
    """Partial update for a news source."""

    name: str | None = Field(default=None, min_length=2, max_length=160)
    allowed_domains: list[str] | None = Field(default=None, max_length=20)
    attribution_text: str | None = Field(default=None, max_length=255)
    enabled: bool | None = None


class NewsSourceResponse(BaseModel):
    """Configured news source."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    feed_url: str
    source_type: str
    allowed_domains: list[str]
    attribution_text: str
    enabled: bool
    last_crawled_at: datetime | None
    created_at: datetime


class CrawlJobResponse(BaseModel):
    """Crawl execution summary."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_id: uuid.UUID
    status: str
    items_fetched: int
    items_inserted: int
    items_skipped_duplicate: int
    retry_count: int
    error_message: str | None
    started_at: datetime
    finished_at: datetime | None


class AIFailureResponse(BaseModel):
    """Failed AI generation record for administrator visibility."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    article_id: uuid.UUID
    cefr_level: str
    ai_provider: str
    ai_model: str
    prompt_version: str
    generation_status: str
    error_message: str | None
    updated_at: datetime


class AIUsageSummaryResponse(BaseModel):
    """Aggregated AI token usage and estimated spend."""

    total_versions_completed: int
    total_versions_failed: int
    total_tokens: int
    total_estimated_cost_usd: float


class AuditLogResponse(BaseModel):
    """Administrative audit entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    resource_type: str
    resource_id: str
    details: dict[str, Any]
    created_at: datetime
