"""AI lesson generation service with caching, budget enforcement, and failure logging."""

import logging
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.db.base import utc_now
from app.integrations.ai.base import AIProviderAdapter
from app.integrations.ai.factory import get_ai_adapter
from app.integrations.ai.prompt_loader import render_lesson_prompt
from app.integrations.ai.quality import validate_lesson_quality
from app.integrations.ai.schemas import AIGeneratedLesson
from app.models.learning import ArticleVocabulary, Quiz, QuizOption, Vocabulary
from app.models.news import ArticleVersion
from app.repositories.news_repository import NewsRepository
from app.schemas.common import CEFRLevel
from app.schemas.news import ArticleVersionDetailResponse
from app.services.news_service import NewsService

logger = logging.getLogger(__name__)


class AIGenerationService:
    """Orchestrates on-demand CEFR adaptation, caching, validation, and telemetry."""

    def __init__(self, db: Session, adapter: AIProviderAdapter | None = None) -> None:
        self.db = db
        self.news = NewsRepository(db)
        self.settings = get_settings()
        self.adapter = adapter or get_ai_adapter()

    def generate_or_get_version(
        self,
        *,
        article_id: uuid.UUID,
        cefr_level: CEFRLevel,
        force_regenerate: bool = False,
    ) -> ArticleVersionDetailResponse:
        """Return a cached CEFR adaptation or generate, validate, and store a new one."""
        article = self.news.get_article(article_id)
        if article is None:
            raise AppError(
                detail="Article not found.",
                code="article_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        prompt_version = self.settings.ai_prompt_version
        existing = self.db.scalar(
            select(ArticleVersion).where(
                ArticleVersion.article_id == article.id,
                ArticleVersion.cefr_level == cefr_level.value,
                ArticleVersion.ai_model == self.adapter.model_name,
                ArticleVersion.prompt_version == prompt_version,
            )
        )
        if existing and existing.generation_status == "completed" and not force_regenerate:
            return NewsService(self.db).build_version_detail(existing)

        self._enforce_daily_budget()

        if existing is None:
            version = ArticleVersion(
                article_id=article.id,
                cefr_level=cefr_level.value,
                generation_status="processing",
                ai_provider=self.adapter.provider_name,
                ai_model=self.adapter.model_name,
                prompt_version=prompt_version,
            )
            self.db.add(version)
        else:
            version = existing
            version.generation_status = "processing"
            version.error_message = None
            self.db.add(version)

        self.db.commit()
        self.db.refresh(version)

        source_name = article.source.name if article.source else "News Publisher"
        excerpt = article.permitted_excerpt or article.summary or article.title

        try:
            prompt_text = render_lesson_prompt(
                prompt_version=prompt_version,
                cefr_level=cefr_level,
                source_name=source_name,
                title=article.title,
                excerpt=excerpt,
            )
            ai_response = self.adapter.generate_lesson(
                title=article.title,
                excerpt=excerpt,
                source_name=source_name,
                target_level=cefr_level,
                prompt_version=prompt_version,
                prompt_text=prompt_text,
            )
            validate_lesson_quality(ai_response.lesson)

            self._persist_lesson_content(version, ai_response.lesson)
            version.adapted_title = ai_response.lesson.adapted_title
            version.short_summary = ai_response.lesson.short_summary
            version.adapted_content = ai_response.lesson.adapted_content
            version.generation_status = "completed"
            version.ai_provider = ai_response.metadata.provider
            version.ai_model = ai_response.metadata.model
            version.prompt_version = ai_response.metadata.prompt_version
            version.token_usage = ai_response.metadata.token_usage
            version.estimated_cost_usd = ai_response.metadata.estimated_cost_usd
            version.error_message = None
            version.generated_at = utc_now()
            self.db.add(version)
            self.db.commit()
            self.db.refresh(version)
            return NewsService(self.db).build_version_detail(version)
        except Exception as exc:
            self.db.rollback()
            logger.exception(
                "AI generation failed for article %s (%s)",
                article_id,
                cefr_level.value,
            )
            version_to_fail = self.db.get(ArticleVersion, version.id)
            if version_to_fail is not None:
                version_to_fail.generation_status = "failed"
                version_to_fail.error_message = str(exc)[:1000]
                self.db.add(version_to_fail)
                self.db.commit()
            raise AppError(
                detail="Failed to generate adapted article version.",
                code="ai_generation_failed",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

    def _enforce_daily_budget(self) -> None:
        if self.adapter.provider_name == "mock":
            return
        since = datetime.now(UTC) - timedelta(hours=24)
        spent_today = float(
            self.db.scalar(
                select(func.coalesce(func.sum(ArticleVersion.estimated_cost_usd), 0.0)).where(
                    ArticleVersion.generated_at >= since
                )
            )
            or 0.0
        )
        if spent_today >= self.settings.ai_daily_budget_usd:
            raise AppError(
                detail="Daily AI generation budget has been reached.",
                code="ai_budget_exceeded",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )

    def _persist_lesson_content(
        self,
        version: ArticleVersion,
        lesson: AIGeneratedLesson,
    ) -> None:
        """Replace version vocabulary and quizzes inside the active transaction."""
        old_vocab = self.db.scalars(
            select(ArticleVocabulary).where(ArticleVocabulary.article_version_id == version.id)
        ).all()
        for link in old_vocab:
            self.db.delete(link)

        old_quizzes = self.db.scalars(
            select(Quiz).where(Quiz.article_version_id == version.id)
        ).all()
        for old_quiz in old_quizzes:
            self.db.delete(old_quiz)
        self.db.flush()

        seen_vocab_ids: set[uuid.UUID] = set()
        for item in lesson.vocabulary:
            lemma = item.lemma.strip().lower()
            pos = item.part_of_speech.strip().lower()
            vocab = self.db.scalar(
                select(Vocabulary).where(
                    Vocabulary.lemma == lemma,
                    Vocabulary.part_of_speech == pos,
                )
            )
            if vocab is None:
                vocab = Vocabulary(
                    word=item.word.strip(),
                    lemma=lemma,
                    part_of_speech=pos,
                    phonetic=item.phonetic.strip(),
                )
                self.db.add(vocab)
                self.db.flush()

            if vocab.id in seen_vocab_ids:
                continue
            seen_vocab_ids.add(vocab.id)
            self.db.add(
                ArticleVocabulary(
                    article_version_id=version.id,
                    vocabulary_id=vocab.id,
                    definition=item.definition.strip(),
                    example=item.example.strip(),
                )
            )

        for idx, q_item in enumerate(lesson.quiz):
            quiz = Quiz(
                article_version_id=version.id,
                question=q_item.question.strip(),
                question_type="multiple_choice",
                explanation=q_item.explanation.strip(),
                order_index=idx,
            )
            self.db.add(quiz)
            self.db.flush()
            for opt_idx, opt_text in enumerate(q_item.options):
                self.db.add(
                    QuizOption(
                        quiz_id=quiz.id,
                        option_index=opt_idx,
                        text=opt_text,
                        is_correct=(opt_idx == q_item.correct_option),
                    )
                )
