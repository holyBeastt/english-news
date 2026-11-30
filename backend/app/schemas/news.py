"""News feed, article, and adapted CEFR version schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import CEFRLevel


class VocabularyItemResponse(BaseModel):
    """Contextualized vocabulary item returned inside an article version."""

    id: uuid.UUID
    word: str
    lemma: str
    part_of_speech: str
    phonetic: str
    definition: str
    example: str


class QuizOptionPublicResponse(BaseModel):
    """Quiz answer option without revealing correctness prior to submission."""

    id: uuid.UUID
    option_index: int
    text: str


class QuizQuestionPublicResponse(BaseModel):
    """Comprehension question attached to an article version."""

    id: uuid.UUID
    question: str
    question_type: str
    order_index: int
    options: list[QuizOptionPublicResponse]


class NewsArticleListItem(BaseModel):
    """Summary card item for the news feed."""

    id: uuid.UUID
    source_id: uuid.UUID
    source_name: str
    attribution_text: str
    title: str
    canonical_url: str
    summary: str
    author: str
    published_at: datetime | None
    estimated_cefr_level: str | None
    available_levels: list[str]


class ArticleVersionSummary(BaseModel):
    """Status summary for an existing CEFR adaptation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    cefr_level: str
    generation_status: str
    ai_provider: str
    ai_model: str
    prompt_version: str
    generated_at: datetime | None


class NewsArticleDetailResponse(BaseModel):
    """Detailed article view with original source attribution and cached CEFR versions."""

    id: uuid.UUID
    source_id: uuid.UUID
    source_name: str
    attribution_text: str
    title: str
    canonical_url: str
    summary: str
    permitted_excerpt: str
    author: str
    published_at: datetime | None
    language: str
    estimated_cefr_level: str | None
    cefr_disclaimer: str = (
        "CEFR levels are AI-assisted estimates for learning guidance, not official certifications."
    )
    versions: list[ArticleVersionSummary]


class ArticleVersionDetailResponse(BaseModel):
    """Full learner-adapted article version with vocabulary and comprehension quiz."""

    id: uuid.UUID
    article_id: uuid.UUID
    cefr_level: CEFRLevel
    adapted_title: str
    short_summary: str
    adapted_content: str
    generation_status: str
    ai_provider: str
    ai_model: str
    prompt_version: str
    token_usage: int
    estimated_cost_usd: float
    generated_at: datetime | None
    cefr_disclaimer: str = (
        "AI-generated adaptation and CEFR estimate; always refer to the original source link."
    )
    vocabulary: list[VocabularyItemResponse]
    quizzes: list[QuizQuestionPublicResponse]


class GenerateArticleVersionRequest(BaseModel):
    """Request to generate (or return cached) CEFR version on demand."""

    cefr_level: CEFRLevel
    force_regenerate: bool = Field(default=False)
