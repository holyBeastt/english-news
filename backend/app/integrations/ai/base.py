"""Abstract AI provider adapter interface."""

from abc import ABC, abstractmethod

from app.integrations.ai.schemas import AIProviderResponse
from app.schemas.common import CEFRLevel


class AIProviderAdapter(ABC):
    """Provider-agnostic interface for CEFR lesson generation."""

    provider_name: str
    model_name: str

    @abstractmethod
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
        """Generate structured CEFR-adapted reading, vocabulary, and quiz output."""
