"""OpenAI-compatible HTTP AI adapter with bounded retries and schema validation."""

import json
import time

import httpx

from app.integrations.ai.base import AIProviderAdapter
from app.integrations.ai.schemas import (
    AIGeneratedLesson,
    AIGenerationMetadata,
    AIProviderResponse,
)
from app.schemas.common import CEFRLevel

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}


class AIProviderError(RuntimeError):
    """Raised when the external AI provider fails or returns invalid structured output."""


class OpenAICompatibleAdapter(AIProviderAdapter):
    """Adapter supporting OpenAI-compatible chat-completions endpoints."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model_name: str,
        timeout_seconds: int = 45,
        max_retries: int = 3,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key.strip():
            raise AIProviderError("AI_API_KEY is required when AI_PROVIDER=openai_compatible.")
        self.provider_name = "openai_compatible"
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(1, max_retries)
        self._client = client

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
        """Call the chat completions endpoint with bounded exponential backoff."""
        del title, excerpt, source_name
        endpoint = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model_name,
            "temperature": 0.3,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": "Respond only with valid JSON matching the requested schema.",
                },
                {"role": "user", "content": prompt_text},
            ],
        }

        own_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout_seconds)
        last_error: Exception | None = None
        try:
            for attempt in range(self.max_retries):
                try:
                    response = client.post(endpoint, headers=headers, json=payload)
                    if response.status_code in RETRYABLE_STATUS_CODES:
                        raise AIProviderError(f"Transient provider HTTP {response.status_code}")
                    response.raise_for_status()
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    parsed = json.loads(content)
                    parsed["cefr_level"] = target_level.value
                    lesson = AIGeneratedLesson.model_validate(parsed)

                    usage = data.get("usage", {})
                    total_tokens = int(usage.get("total_tokens") or 0)
                    # Conservative default estimate ($0.002 per 1k tokens) when provider omits cost.
                    estimated_cost = round((total_tokens / 1000.0) * 0.002, 6)
                    return AIProviderResponse(
                        lesson=lesson,
                        metadata=AIGenerationMetadata(
                            provider=self.provider_name,
                            model=self.model_name,
                            prompt_version=prompt_version,
                            token_usage=total_tokens,
                            estimated_cost_usd=estimated_cost,
                        ),
                    )
                except (httpx.TimeoutException, httpx.TransportError, AIProviderError) as exc:
                    last_error = exc
                    if attempt + 1 < self.max_retries:
                        time.sleep(min(4.0, 0.5 * (2**attempt)))
                        continue
                    break
                except (KeyError, ValueError, TypeError) as exc:
                    raise AIProviderError(f"Invalid AI structured output: {exc}") from exc
            raise AIProviderError(f"AI provider failed after retries: {last_error}")
        finally:
            if own_client:
                client.close()
