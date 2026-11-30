"""Vocabulary bookmarking, quiz grading, and learner progress service."""

import uuid

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.repositories.learning_repository import LearningRepository
from app.repositories.news_repository import NewsRepository
from app.schemas.learning import (
    QuizResultFeedback,
    QuizSubmitRequest,
    QuizSubmitResponse,
    UserProgressEntryResponse,
    UserProgressSummaryResponse,
    UserVocabularyResponse,
    VocabularySaveRequest,
    VocabularyStatus,
)


class LearningService:
    """Orchestrates saved vocabulary, quiz grading, and progress tracking."""

    def __init__(self, db: Session) -> None:
        self.learning = LearningRepository(db)
        self.news = NewsRepository(db)

    def save_vocabulary(
        self,
        *,
        user_id: uuid.UUID,
        vocabulary_id: uuid.UUID,
        payload: VocabularySaveRequest,
    ) -> UserVocabularyResponse:
        """Bookmark or update mastery status for a vocabulary item."""
        vocab = self.learning.get_vocabulary(vocabulary_id)
        if vocab is None:
            raise AppError(
                detail="Vocabulary entry not found.",
                code="vocabulary_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        entry = self.learning.upsert_user_vocabulary(
            user_id=user_id,
            vocabulary_id=vocabulary_id,
            status=payload.status.value,
        )
        return UserVocabularyResponse(
            vocabulary_id=vocab.id,
            word=vocab.word,
            lemma=vocab.lemma,
            part_of_speech=vocab.part_of_speech,
            phonetic=vocab.phonetic,
            status=VocabularyStatus(entry.status),
            saved_at=entry.saved_at,
            updated_at=entry.updated_at,
        )

    def list_user_vocabulary(self, user_id: uuid.UUID) -> list[UserVocabularyResponse]:
        """List all saved vocabulary entries for a learner."""
        entries = self.learning.list_user_vocabulary(user_id)
        return [
            UserVocabularyResponse(
                vocabulary_id=entry.vocabulary.id,
                word=entry.vocabulary.word,
                lemma=entry.vocabulary.lemma,
                part_of_speech=entry.vocabulary.part_of_speech,
                phonetic=entry.vocabulary.phonetic,
                status=VocabularyStatus(entry.status),
                saved_at=entry.saved_at,
                updated_at=entry.updated_at,
            )
            for entry in entries
        ]

    def remove_user_vocabulary(self, user_id: uuid.UUID, vocabulary_id: uuid.UUID) -> None:
        """Delete a bookmarked vocabulary word."""
        removed = self.learning.delete_user_vocabulary(user_id, vocabulary_id)
        if not removed:
            raise AppError(
                detail="Saved vocabulary item not found.",
                code="saved_vocabulary_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

    def submit_quiz(
        self,
        *,
        user_id: uuid.UUID,
        article_version_id: uuid.UUID,
        payload: QuizSubmitRequest,
    ) -> QuizSubmitResponse:
        """Grade submitted answers against an article version's quiz and record progress."""
        version = self.news.get_version_by_id(article_version_id)
        if version is None:
            raise AppError(
                detail="Article version not found.",
                code="article_version_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        quizzes = self.learning.list_quizzes_for_version(article_version_id)
        if not quizzes:
            raise AppError(
                detail="No quiz questions exist for this article version.",
                code="quiz_not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        submitted_by_id = {ans.quiz_id: ans.selected_option_index for ans in payload.answers}
        results: list[QuizResultFeedback] = []
        score = 0

        for quiz in quizzes:
            if quiz.id not in submitted_by_id:
                raise AppError(
                    detail=f"Missing answer for question {quiz.id}.",
                    code="incomplete_quiz_submission",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            selected_idx = submitted_by_id[quiz.id]
            correct_opt = next((opt for opt in quiz.options if opt.is_correct), None)
            if correct_opt is None:
                raise AppError(
                    detail="Quiz data is invalid: missing correct option.",
                    code="invalid_quiz_data",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )
            is_correct = selected_idx == correct_opt.option_index
            if is_correct:
                score += 1
            results.append(
                QuizResultFeedback(
                    quiz_id=quiz.id,
                    selected_option_index=selected_idx,
                    correct_option_index=correct_opt.option_index,
                    is_correct=is_correct,
                    explanation=quiz.explanation,
                )
            )

        total_questions = len(quizzes)
        self.learning.upsert_user_progress(
            user_id=user_id,
            article_version_id=article_version_id,
            score=score,
            total_questions=total_questions,
        )
        accuracy = round((score / total_questions) * 100, 1) if total_questions else 0.0
        return QuizSubmitResponse(
            article_version_id=article_version_id,
            score=score,
            total_questions=total_questions,
            accuracy_percent=accuracy,
            results=results,
        )

    def get_progress_summary(self, user_id: uuid.UUID) -> UserProgressSummaryResponse:
        """Compute learner dashboard summary across articles, quizzes, and vocabulary."""
        progress_rows = self.learning.list_user_progress_with_articles(user_id)
        saved_vocab = self.learning.list_user_vocabulary(user_id)

        total_score = sum(row.score for row, _ in progress_rows)
        total_questions = sum(row.total_questions for row, _ in progress_rows)
        avg_percent = round((total_score / total_questions) * 100, 1) if total_questions else 0.0

        recent = [
            UserProgressEntryResponse(
                article_version_id=progress.article_version_id,
                article_id=version.article_id,
                article_title=version.adapted_title
                or (version.article.title if version.article else "Untitled"),
                cefr_level=version.cefr_level,
                score=progress.score,
                total_questions=progress.total_questions,
                completed_at=progress.completed_at,
            )
            for progress, version in progress_rows[:20]
        ]

        return UserProgressSummaryResponse(
            articles_completed=len(progress_rows),
            quizzes_taken=len(progress_rows),
            average_score_percent=avg_percent,
            saved_vocabulary_count=len(saved_vocab),
            mastered_vocabulary_count=sum(1 for item in saved_vocab if item.status == "mastered"),
            recent_progress=recent,
        )
