"""Vocabulary, quizzes, bookmarks, and learner progress ORM models."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin, utc_now


class Vocabulary(UUIDPrimaryKeyMixin, Base):
    """Canonical dictionary entry extracted from learning materials."""

    __tablename__ = "vocabularies"
    __table_args__ = (
        UniqueConstraint("lemma", "part_of_speech", name="uq_vocabularies_lemma_pos"),
    )

    word: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    lemma: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    part_of_speech: Mapped[str] = mapped_column(String(64), default="noun", nullable=False)
    phonetic: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class ArticleVocabulary(UUIDPrimaryKeyMixin, Base):
    """Vocabulary item contextualized for a specific adapted article version."""

    __tablename__ = "article_vocabularies"
    __table_args__ = (
        UniqueConstraint(
            "article_version_id",
            "vocabulary_id",
            name="uq_article_vocabularies_version_vocab",
        ),
    )

    article_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("article_versions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    vocabulary_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vocabularies.id", ondelete="CASCADE"),
        nullable=False,
    )
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    example: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    vocabulary: Mapped[Vocabulary] = relationship()


class Quiz(UUIDPrimaryKeyMixin, Base):
    """Reading comprehension question attached to an article version."""

    __tablename__ = "quizzes"

    article_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("article_versions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(
        String(32),
        default="multiple_choice",
        nullable=False,
    )
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    options: Mapped[list["QuizOption"]] = relationship(
        back_populates="quiz",
        cascade="all, delete-orphan",
        order_by="QuizOption.option_index",
    )


class QuizOption(UUIDPrimaryKeyMixin, Base):
    """Answer option for a reading comprehension question."""

    __tablename__ = "quiz_options"

    quiz_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    option_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    quiz: Mapped[Quiz] = relationship(back_populates="options")


class UserVocabulary(UUIDPrimaryKeyMixin, Base):
    """User-bookmarked vocabulary item and mastery status."""

    __tablename__ = "user_vocabularies"
    __table_args__ = (
        UniqueConstraint("user_id", "vocabulary_id", name="uq_user_vocabularies_user_vocab"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    vocabulary_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vocabularies.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), default="saved", nullable=False)
    saved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    vocabulary: Mapped[Vocabulary] = relationship()


class UserProgress(UUIDPrimaryKeyMixin, Base):
    """Completed reading and quiz progress per user and article version."""

    __tablename__ = "user_progress"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "article_version_id",
            name="uq_user_progress_user_article_version",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    article_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("article_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )
