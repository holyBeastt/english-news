"""Vocabulary bookmarking, quiz submission, and progress endpoints."""

import uuid

from fastapi import APIRouter, status

from app.api.v1.deps import CurrentUser, DbSession
from app.schemas.learning import (
    QuizSubmitRequest,
    QuizSubmitResponse,
    UserProgressSummaryResponse,
    UserVocabularyResponse,
    VocabularySaveRequest,
)
from app.services.learning_service import LearningService

router = APIRouter()


@router.get("/vocabulary", response_model=list[UserVocabularyResponse])
def list_my_vocabulary(
    current_user: CurrentUser,
    db: DbSession,
) -> list[UserVocabularyResponse]:
    """List saved vocabulary words for the authenticated learner."""
    return LearningService(db).list_user_vocabulary(current_user.id)


@router.post("/vocabulary/{vocabulary_id}/save", response_model=UserVocabularyResponse)
def save_vocabulary_word(
    vocabulary_id: uuid.UUID,
    payload: VocabularySaveRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> UserVocabularyResponse:
    """Save or update mastery status for a vocabulary word."""
    return LearningService(db).save_vocabulary(
        user_id=current_user.id,
        vocabulary_id=vocabulary_id,
        payload=payload,
    )


@router.delete("/vocabulary/{vocabulary_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_vocabulary(
    vocabulary_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> None:
    """Remove a bookmarked vocabulary word."""
    LearningService(db).remove_user_vocabulary(current_user.id, vocabulary_id)


@router.post("/quizzes/{article_version_id}/submit", response_model=QuizSubmitResponse)
def submit_quiz(
    article_version_id: uuid.UUID,
    payload: QuizSubmitRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> QuizSubmitResponse:
    """Grade comprehension quiz answers and record learner progress."""
    return LearningService(db).submit_quiz(
        user_id=current_user.id,
        article_version_id=article_version_id,
        payload=payload,
    )


@router.get("/progress/me", response_model=UserProgressSummaryResponse)
def get_my_progress(
    current_user: CurrentUser,
    db: DbSession,
) -> UserProgressSummaryResponse:
    """Return reading and quiz completion metrics for the current learner."""
    return LearningService(db).get_progress_summary(current_user.id)
