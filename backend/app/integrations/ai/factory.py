"""AI provider adapter factory."""

from app.core.config import get_settings
from app.integrations.ai.base import AIProviderAdapter
from app.integrations.ai.mock_adapter import MockAIAdapter
from app.integrations.ai.openai_compatible_adapter import OpenAICompatibleAdapter


def get_ai_adapter() -> AIProviderAdapter:
    """Instantiate the configured AI provider adapter."""
    settings = get_settings()
    provider = settings.ai_provider.strip().lower()
    if provider == "mock":
        return MockAIAdapter(model_name=settings.ai_model)
    if provider in {"openai", "openai_compatible"}:
        return OpenAICompatibleAdapter(
            api_key=settings.ai_api_key,
            base_url=settings.ai_base_url,
            model_name=settings.ai_model,
            timeout_seconds=settings.ai_timeout_seconds,
            max_retries=settings.ai_max_retries,
        )
    raise ValueError(f"Unsupported AI provider: {settings.ai_provider!r}")
