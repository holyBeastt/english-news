"""Vocabulary bookmarking, quiz submission, and progress schemas."""

import uuid
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class VocabularyStatus(StrEnum):
    """Learner mastery status for saved vocabulary."""

    SAVED = "saved"
    LEARNING = "learning"
    MASTERED = "mastered"


class VocabularySaveRequest(BaseModel):
    """Request to bookmark or update mastery status for a vocabulary item."""

    status: VocabularyStatus = VocabularyStatus.SAVED


class UserVocabularyResponse(BaseModel):
    """Saved vocabulary entry with dictionary metadata."""

    vocabulary_id: uuid.UUID
    word: str
    lemma: str
    part_of_speech: str
    phonetic: str
    status: VocabularyStatus
    saved_at: datetime
    updated_at: datetime


class QuizAnswerItem(BaseModel):
    """Selected option for one question."""

    quiz_id: uuid.UUID
    selected_option_index: int = Field(ge=0, le=10)


class QuizSubmitRequest(BaseModel):
    """Submission of answers for an article version's quiz."""

    answers: list[QuizAnswerItem] = Field(min_length=1)


class QuizResultFeedback(BaseModel):
    """Per-question grading feedback."""

    quiz_id: uuid.UUID
    selected_option_index: int
    correct_option_index: int
    is_correct: bool
    explanation: str


class QuizSubmitResponse(BaseModel):
    """Graded quiz result and updated progress summary."""

    article_version_id: uuid.UUID
    score: int
    total_questions: int
    accuracy_percent: float
    results: list[QuizResultFeedback]


class UserProgressEntryResponse(BaseModel):
    """Completed article version progress item."""

    article_version_id: uuid.UUID
    article_id: uuid.UUID
    article_title: str
    cefr_level: str
    score: int
    total_questions: int
    completed_at: datetime


class UserProgressSummaryResponse(BaseModel):
    """Overall learner progress metrics."""

    articles_completed: int
    quizzes_taken: int
    average_score_percent: float
    saved_vocabulary_count: int
    mastered_vocabulary_count: int
    recent_progress: list[UserProgressEntryResponse]
