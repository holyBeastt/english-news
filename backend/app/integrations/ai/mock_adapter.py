"""Deterministic local AI adapter for development, offline testing, and CI."""

import re

from app.integrations.ai.base import AIProviderAdapter
from app.integrations.ai.schemas import (
    AIGeneratedLesson,
    AIGenerationMetadata,
    AIProviderResponse,
    AIQuizItem,
    AIVocabularyItem,
)
from app.schemas.common import CEFRLevel

_LEVEL_GUIDE: dict[CEFRLevel, tuple[str, str]] = {
    CEFRLevel.A1: (
        "Simple News",
        "This news story uses short, clear sentences for beginner readers.",
    ),
    CEFRLevel.A2: (
        "Easy English",
        "This report explains the main facts using everyday English words.",
    ),
    CEFRLevel.B1: (
        "Intermediate Brief",
        "This intermediate adaptation highlights key details and useful expressions.",
    ),
    CEFRLevel.B2: (
        "Upper-Intermediate Analysis",
        "This upper-intermediate edition connects context, causes, and broader impact.",
    ),
    CEFRLevel.C1: (
        "Advanced Briefing",
        "This advanced summary examines nuance, policy implications, and precise vocabulary.",
    ),
    CEFRLevel.C2: (
        "Proficient Editorial",
        "This proficient reading maintains sophisticated phrasing and analytical depth.",
    ),
}

_STOPWORDS = {
    "about",
    "after",
    "before",
    "could",
    "every",
    "first",
    "other",
    "their",
    "there",
    "these",
    "those",
    "which",
    "while",
    "world",
    "would",
}


class MockAIAdapter(AIProviderAdapter):
    """Deterministic adapter generating grounded CEFR lessons without external API calls."""

    def __init__(self, model_name: str = "mock-cefr-v1") -> None:
        self.provider_name = "mock"
        self.model_name = model_name

    def generate_lesson(
        self,
        *,
        title: str,
        excerpt: str,
        source_name: str,
        target_level: CEFRLevel,
        prompt_version: str,
        prompt_text: str,
    ) -> AIProviderResponse:
        """Build a structured lesson grounded in the article's title and excerpt."""
        label, framing = _LEVEL_GUIDE[target_level]
        clean_title = title.strip()
        clean_excerpt = excerpt.strip() or clean_title
        source_label = source_name.strip() or "the original publisher"

        adapted_title = f"[{target_level.value}] {clean_title}"
        short_summary = f"{label} summary based on {source_label}: {clean_excerpt[:220]}"
        adapted_content = (
            f"{framing}\n\n"
            f"Headline focus: {clean_title}. According to {source_label}, "
            f"{clean_excerpt}\n\n"
            f"As you read at level {target_level.value}, pay attention to the key "
            f"vocabulary below and compare the ideas with the original news report."
        )

        keywords = self._extract_keywords(f"{clean_title} {clean_excerpt}")
        vocab_items = [
            AIVocabularyItem(
                word=kw,
                lemma=kw.lower(),
                part_of_speech="noun",
                phonetic=f"/{kw.lower()}/",
                definition=f"Key term related to this report about {clean_title[:60]}.",
                example=f"The article highlights '{kw}' while discussing {clean_title[:50]}.",
            )
            for kw in keywords[:4]
        ]

        quizzes = [
            AIQuizItem(
                question=f"Which publisher originally reported '{clean_title[:80]}'?",
                options=[
                    source_label,
                    "A fictional sports club",
                    "An unrelated weather radio",
                    "An anonymous personal diary",
                ],
                correct_option=0,
                explanation=f"The article attributes this story to {source_label}.",
            ),
            AIQuizItem(
                question="What CEFR level is this adapted reading guide written for?",
                options=[
                    "Level Z9",
                    target_level.value,
                    "Musical notation",
                    "Programming syntax",
                ],
                correct_option=1,
                explanation=f"This version was adapted specifically for CEFR {target_level.value}.",
            ),
        ]

        lesson = AIGeneratedLesson(
            cefr_level=target_level,
            short_summary=short_summary,
            adapted_title=adapted_title[:500],
            adapted_content=adapted_content,
            vocabulary=vocab_items,
            quiz=quizzes,
        )
        token_estimate = max(80, (len(prompt_text) + len(adapted_content)) // 4)
        return AIProviderResponse(
            lesson=lesson,
            metadata=AIGenerationMetadata(
                provider=self.provider_name,
                model=self.model_name,
                prompt_version=prompt_version,
                token_usage=token_estimate,
                estimated_cost_usd=0.0,
            ),
        )

    @staticmethod
    def _extract_keywords(text: str) -> list[str]:
        candidates = re.findall(r"[A-Za-z]{5,}", text)
        unique: list[str] = []
        seen: set[str] = set()
        for word in candidates:
            low = word.lower()
            if low in _STOPWORDS or low in seen:
                continue
            seen.add(low)
            unique.append(low)
        for fallback in ("report", "global", "policy", "community"):
            if len(unique) >= 4:
                break
            if fallback not in seen:
                unique.append(fallback)
                seen.add(fallback)
        return unique
