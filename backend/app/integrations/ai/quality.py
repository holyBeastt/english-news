"""Quality validation checks for generated AI lessons."""

from app.integrations.ai.schemas import AIGeneratedLesson

DISALLOWED_PLACEHOLDERS = ("lorem ipsum", "todo:", "[insert", "placeholder text")


class QualityCheckError(ValueError):
    """Raised when generated AI output fails pedagogical or structural quality checks."""


def validate_lesson_quality(lesson: AIGeneratedLesson) -> None:
    """Verify minimum content length, placeholder absence, and quiz/vocabulary sanity."""
    lowered_content = lesson.adapted_content.lower()
    for marker in DISALLOWED_PLACEHOLDERS:
        if marker in lowered_content:
            raise QualityCheckError(f"Generated text contains placeholder marker: {marker!r}")

    word_count = len(lesson.adapted_content.split())
    if word_count < 15:
        raise QualityCheckError(
            f"Adapted content is too short ({word_count} words; minimum is 15)."
        )

    if len(lesson.vocabulary) < 1:
        raise QualityCheckError("At least one vocabulary item is required.")

    if len(lesson.quiz) < 1:
        raise QualityCheckError("At least one comprehension question is required.")
