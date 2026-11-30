"""Typed Pydantic schemas for validated AI lesson generation output."""

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import CEFRLevel


class AIVocabularyItem(BaseModel):
    """Extracted vocabulary entry with learner-friendly definition and example."""

    word: str = Field(min_length=1, max_length=120)
    lemma: str = Field(default="", max_length=120)
    part_of_speech: str = Field(default="noun", min_length=1, max_length=64)
    phonetic: str = Field(default="", max_length=120)
    definition: str = Field(min_length=4, max_length=500)
    example: str = Field(min_length=5, max_length=500)

    @model_validator(mode="after")
    def populate_lemma(self) -> "AIVocabularyItem":
        """Default lemma to lowercase word if omitted."""
        if not self.lemma.strip():
            self.lemma = self.word.strip().lower()
        return self


class AIQuizItem(BaseModel):
    """Reading comprehension multiple-choice question."""

    question: str = Field(min_length=8, max_length=500)
    options: list[str] = Field(min_length=2, max_length=4)
    correct_option: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=5, max_length=600)

    @model_validator(mode="after")
    def validate_options_and_answer(self) -> "AIQuizItem":
        """Ensure correct_option indexes an existing unique option."""
        cleaned = [opt.strip() for opt in self.options if opt.strip()]
        if len(cleaned) != len(self.options):
            raise ValueError("Quiz options must not be blank.")
        if len({opt.lower() for opt in cleaned}) != len(cleaned):
            raise ValueError("Quiz options must be distinct.")
        if self.correct_option >= len(cleaned):
            raise ValueError("correct_option must be a valid option index.")
        self.options = cleaned
        return self


class AIGeneratedLesson(BaseModel):
    """Validated structured output returned by any AI provider adapter."""

    cefr_level: CEFRLevel
    short_summary: str = Field(min_length=10, max_length=600)
    adapted_title: str = Field(min_length=4, max_length=500)
    adapted_content: str = Field(min_length=40, max_length=8000)
    vocabulary: list[AIVocabularyItem] = Field(min_length=1, max_length=12)
    quiz: list[AIQuizItem] = Field(min_length=1, max_length=8)


class AIGenerationMetadata(BaseModel):
    """Provider execution and token cost metadata."""

    provider: str
    model: str
    prompt_version: str
    token_usage: int = Field(ge=0)
    estimated_cost_usd: float = Field(ge=0.0)


class AIProviderResponse(BaseModel):
    """Combined validated lesson and generation telemetry."""

    lesson: AIGeneratedLesson
    metadata: AIGenerationMetadata
