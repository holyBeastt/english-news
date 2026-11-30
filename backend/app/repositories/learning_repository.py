"""Vocabulary, quiz, and learner progress persistence repository."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.learning import (
    ArticleVocabulary,
    Quiz,
    UserProgress,
    UserVocabulary,
    Vocabulary,
)
from app.models.news import ArticleVersion


class LearningRepository:
    """Data access helpers for vocabulary, quizzes, and user progress."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_article_vocabulary(self, article_version_id: uuid.UUID) -> list[ArticleVocabulary]:
        """Fetch vocabulary items attached to a specific article version."""
        stmt = (
            select(ArticleVocabulary)
            .options(selectinload(ArticleVocabulary.vocabulary))
            .where(ArticleVocabulary.article_version_id == article_version_id)
        )
        return list(self.db.scalars(stmt).all())

    def list_quizzes_for_version(self, article_version_id: uuid.UUID) -> list[Quiz]:
        """Fetch ordered quiz questions and options for an article version."""
        stmt = (
            select(Quiz)
            .options(selectinload(Quiz.options))
            .where(Quiz.article_version_id == article_version_id)
            .order_by(Quiz.order_index.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_vocabulary(self, vocabulary_id: uuid.UUID) -> Vocabulary | None:
        """Fetch a dictionary entry by ID."""
        return self.db.get(Vocabulary, vocabulary_id)

    def get_user_vocabulary(
        self,
        user_id: uuid.UUID,
        vocabulary_id: uuid.UUID,
    ) -> UserVocabulary | None:
        """Fetch a user's saved vocabulary entry."""
        stmt = select(UserVocabulary).where(
            UserVocabulary.user_id == user_id,
            UserVocabulary.vocabulary_id == vocabulary_id,
        )
        return self.db.scalar(stmt)

    def upsert_user_vocabulary(
        self,
        user_id: uuid.UUID,
        vocabulary_id: uuid.UUID,
        status: str,
    ) -> UserVocabulary:
        """Bookmark or update status for a vocabulary item."""
        entry = self.get_user_vocabulary(user_id, vocabulary_id)
        if entry is None:
            entry = UserVocabulary(
                user_id=user_id,
                vocabulary_id=vocabulary_id,
                status=status,
            )
            self.db.add(entry)
        else:
            entry.status = status
            self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def list_user_vocabulary(self, user_id: uuid.UUID) -> list[UserVocabulary]:
        """List all vocabulary saved by a user."""
        stmt = (
            select(UserVocabulary)
            .options(selectinload(UserVocabulary.vocabulary))
            .where(UserVocabulary.user_id == user_id)
            .order_by(UserVocabulary.updated_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def delete_user_vocabulary(self, user_id: uuid.UUID, vocabulary_id: uuid.UUID) -> bool:
        """Remove a saved vocabulary bookmark."""
        entry = self.get_user_vocabulary(user_id, vocabulary_id)
        if entry is None:
            return False
        self.db.delete(entry)
        self.db.commit()
        return True

    def upsert_user_progress(
        self,
        *,
        user_id: uuid.UUID,
        article_version_id: uuid.UUID,
        score: int,
        total_questions: int,
    ) -> UserProgress:
        """Create or update reading and quiz score progress."""
        stmt = select(UserProgress).where(
            UserProgress.user_id == user_id,
            UserProgress.article_version_id == article_version_id,
        )
        progress = self.db.scalar(stmt)
        if progress is None:
            progress = UserProgress(
                user_id=user_id,
                article_version_id=article_version_id,
                score=score,
                total_questions=total_questions,
            )
            self.db.add(progress)
        else:
            progress.score = score
            progress.total_questions = total_questions
            self.db.add(progress)
        self.db.commit()
        self.db.refresh(progress)
        return progress

    def list_user_progress_with_articles(
        self,
        user_id: uuid.UUID,
    ) -> list[tuple[UserProgress, ArticleVersion]]:
        """List completed article versions for a user joined with article metadata."""
        stmt = (
            select(UserProgress, ArticleVersion)
            .join(ArticleVersion, UserProgress.article_version_id == ArticleVersion.id)
            .options(selectinload(ArticleVersion.article))
            .where(UserProgress.user_id == user_id)
            .order_by(UserProgress.completed_at.desc())
        )
        return list(self.db.execute(stmt).all())  # type: ignore[arg-type]
