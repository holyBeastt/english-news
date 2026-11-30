"""News feed and article version retrieval service."""

import uuid

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.news import ArticleVersion, NewsArticle
from app.repositories.learning_repository import LearningRepository
from app.repositories.news_repository import NewsRepository
from app.schemas.common import CEFRLevel, PaginatedResponse
from app.schemas.news import (
    ArticleVersionDetailResponse,
    ArticleVersionSummary,
    NewsArticleDetailResponse,
    NewsArticleListItem,
    QuizOptionPublicResponse,
    QuizQuestionPublicResponse,
    VocabularyItemResponse,
)


class NewsService:
    """Coordinates news listing, article details, and cached CEFR versions."""

    def __init__(self, db: Session) -> None:
        self.news = NewsRepository(db)
        self.learning = LearningRepository(db)

    def list_news(
        self,
        *,
        cefr_level: CEFRLevel | None = None,
        source_id: uuid.UUID | None = None,
        query: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[NewsArticleListItem]:
        """List approved articles with source attribution and available versions."""
        articles, total = self.news.list_articles(
            cefr_level=cefr_level.value if cefr_level else None,
            source_id=source_id,
            query=query,
            page=page,
            page_size=page_size,
        )
        items = [self._to_list_item(article) for article in articles]
        return PaginatedResponse[NewsArticleListItem](
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_article_detail(self, article_id: uuid.UUID) -> NewsArticleDetailResponse:
        """Fetch canonical article metadata, publisher attribution, and cached versions."""
        article = self.news.get_article(article_id)
        if article is None:
            raise AppError(
                detail="Article not found.",
                code="article_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        versions = [
            ArticleVersionSummary.model_validate(v)
            for v in sorted(article.versions, key=lambda item: item.cefr_level)
        ]
        return NewsArticleDetailResponse(
            id=article.id,
            source_id=article.source_id,
            source_name=article.source.name if article.source else "Unknown source",
            attribution_text=(article.source.attribution_text if article.source else ""),
            title=article.title,
            canonical_url=article.canonical_url,
            summary=article.summary,
            permitted_excerpt=article.permitted_excerpt,
            author=article.author,
            published_at=article.published_at,
            language=article.language,
            estimated_cefr_level=article.estimated_cefr_level,
            versions=versions,
        )

    def get_article_version(
        self,
        article_id: uuid.UUID,
        cefr_level: CEFRLevel,
    ) -> ArticleVersionDetailResponse:
        """Return a cached completed CEFR version with vocabulary and quizzes."""
        version = self.news.get_cached_version(article_id, cefr_level.value)
        if version is None:
            raise AppError(
                detail=f"No adapted version found for level {cefr_level.value}.",
                code="article_version_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self.build_version_detail(version)

    def build_version_detail(self, version: ArticleVersion) -> ArticleVersionDetailResponse:
        """Assemble full learning materials for a completed article version."""
        article_vocab = self.learning.list_article_vocabulary(version.id)
        quizzes = self.learning.list_quizzes_for_version(version.id)

        vocab_items = [
            VocabularyItemResponse(
                id=entry.vocabulary.id,
                word=entry.vocabulary.word,
                lemma=entry.vocabulary.lemma,
                part_of_speech=entry.vocabulary.part_of_speech,
                phonetic=entry.vocabulary.phonetic,
                definition=entry.definition,
                example=entry.example,
            )
            for entry in article_vocab
        ]
        quiz_items = [
            QuizQuestionPublicResponse(
                id=quiz.id,
                question=quiz.question,
                question_type=quiz.question_type,
                order_index=quiz.order_index,
                options=[
                    QuizOptionPublicResponse(
                        id=opt.id,
                        option_index=opt.option_index,
                        text=opt.text,
                    )
                    for opt in quiz.options
                ],
            )
            for quiz in quizzes
        ]
        return ArticleVersionDetailResponse(
            id=version.id,
            article_id=version.article_id,
            cefr_level=CEFRLevel(version.cefr_level),
            adapted_title=version.adapted_title,
            short_summary=version.short_summary,
            adapted_content=version.adapted_content,
            generation_status=version.generation_status,
            ai_provider=version.ai_provider,
            ai_model=version.ai_model,
            prompt_version=version.prompt_version,
            token_usage=version.token_usage,
            estimated_cost_usd=version.estimated_cost_usd,
            generated_at=version.generated_at,
            vocabulary=vocab_items,
            quizzes=quiz_items,
        )

    @staticmethod
    def _to_list_item(article: NewsArticle) -> NewsArticleListItem:
        completed_levels = sorted(
            {v.cefr_level for v in article.versions if v.generation_status == "completed"}
        )
        return NewsArticleListItem(
            id=article.id,
            source_id=article.source_id,
            source_name=article.source.name if article.source else "Unknown source",
            attribution_text=(article.source.attribution_text if article.source else ""),
            title=article.title,
            canonical_url=article.canonical_url,
            summary=article.summary,
            author=article.author,
            published_at=article.published_at,
            estimated_cefr_level=article.estimated_cefr_level,
            available_levels=completed_levels,
        )
