"""Tests for AI provider adapters, caching, quality validation, retries, and eval dataset."""

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.integrations.ai.base import AIProviderAdapter
from app.integrations.ai.mock_adapter import MockAIAdapter
from app.integrations.ai.openai_compatible_adapter import (
    AIProviderError,
    OpenAICompatibleAdapter,
)
from app.integrations.ai.prompt_loader import render_lesson_prompt
from app.integrations.ai.quality import QualityCheckError, validate_lesson_quality
from app.integrations.ai.schemas import AIGeneratedLesson, AIProviderResponse
from app.models.news import ArticleVersion, NewsArticle, NewsSource
from app.schemas.common import CEFRLevel
from app.services.ai_service import AIGenerationService


def _seed_article(db_session: Session) -> NewsArticle:
    source = NewsSource(
        name="World Science Feed",
        feed_url="https://example.org/world-science.xml",
        source_type="rss",
        allowed_domains=["example.org"],
        attribution_text="World Science Feed",
        enabled=True,
    )
    db_session.add(source)
    db_session.flush()

    article = NewsArticle(
        source_id=source.id,
        title="Cities Expand Solar Microgrids to Improve Resilience",
        canonical_url="https://example.org/articles/solar-microgrids",
        summary="Municipalities are deploying neighborhood solar batteries.",
        permitted_excerpt=(
            "Local energy planners installed solar microgrids across hospitals and schools "
            "to keep essential power running during extreme storms."
        ),
        author="M. Rivera",
        published_at=datetime.now(UTC),
        content_hash="solar-microgrid-hash-1",
        estimated_cefr_level="B2",
        suitability_status="approved",
    )
    db_session.add(article)
    db_session.commit()
    db_session.refresh(article)
    return article


def test_ai_schema_and_quality_checks_reject_invalid_outputs() -> None:
    with pytest.raises(ValidationError):
        AIGeneratedLesson.model_validate(
            {
                "cefr_level": "B1",
                "short_summary": "Short valid summary.",
                "adapted_title": "Valid Adapted Title",
                "adapted_content": (
                    "This passage has more than enough words to satisfy length rules."
                ),
                "vocabulary": [
                    {
                        "word": "grid",
                        "part_of_speech": "noun",
                        "definition": "A power distribution network.",
                        "example": "The grid carries electricity to homes.",
                    }
                ],
                "quiz": [
                    {
                        "question": "What carries power?",
                        "options": ["Grid", "Grid"],
                        "correct_option": 0,
                        "explanation": "Duplicate options should fail validation.",
                    }
                ],
            }
        )

    bad_lesson = AIGeneratedLesson.model_validate(
        {
            "cefr_level": "A2",
            "short_summary": "Short valid summary.",
            "adapted_title": "Valid Adapted Title",
            "adapted_content": (
                "Lorem ipsum placeholder content repeated to satisfy minimum character length."
            ),
            "vocabulary": [
                {
                    "word": "solar",
                    "part_of_speech": "adjective",
                    "definition": "Related to energy from the sun.",
                    "example": "Solar panels generate clean electricity.",
                }
            ],
            "quiz": [
                {
                    "question": "Where does solar power come from?",
                    "options": ["The sun", "Coal"],
                    "correct_option": 0,
                    "explanation": "Solar means from the sun.",
                }
            ],
        }
    )
    with pytest.raises(QualityCheckError):
        validate_lesson_quality(bad_lesson)


def test_openai_compatible_adapter_retries_transient_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("time.sleep", lambda _s: None)
    attempts = {"count": 0}
    valid_json = {
        "cefr_level": "B1",
        "short_summary": "Cities build neighborhood solar batteries.",
        "adapted_title": "Neighborhood Solar Batteries Keep Power On",
        "adapted_content": (
            "City planners are building solar microgrids at schools and hospitals. "
            "These local systems store clean energy and keep important services running."
        ),
        "vocabulary": [
            {
                "word": "resilience",
                "part_of_speech": "noun",
                "definition": "The ability to recover quickly from difficulties.",
                "example": "Microgrids improve neighborhood energy resilience.",
            }
        ],
        "quiz": [
            {
                "question": "Why do planners install solar microgrids?",
                "options": ["To keep essential power running", "To stop all sunlight"],
                "correct_option": 0,
                "explanation": "They keep power running at schools and hospitals.",
            }
        ],
    }

    def handler(_request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(503, json={"error": "upstream busy"})
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": json.dumps(valid_json)}}],
                "usage": {"total_tokens": 350},
            },
        )

    adapter = OpenAICompatibleAdapter(
        api_key="test-key",
        base_url="https://api.example.com/v1",
        model_name="test-llm",
        max_retries=3,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    response = adapter.generate_lesson(
        title="Solar Microgrids",
        excerpt="Schools install solar batteries.",
        source_name="World Science Feed",
        target_level=CEFRLevel.B1,
        prompt_version="v1.0.0",
        prompt_text="prompt",
    )
    assert attempts["count"] == 2
    assert response.metadata.token_usage == 350
    assert response.lesson.adapted_title == "Neighborhood Solar Batteries Keep Power On"


def test_on_demand_generation_caches_result_and_logs_failures(
    client: TestClient,
    db_session: Session,
    admin_headers: dict[str, str],
) -> None:
    article = _seed_article(db_session)

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "reader@example.com", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    first = client.post(
        f"/api/v1/articles/{article.id}/generate",
        headers=headers,
        json={"cefr_level": "A2"},
    )
    assert first.status_code == 200
    first_data = first.json()
    assert first_data["cefr_level"] == "A2"
    assert first_data["generation_status"] == "completed"
    assert len(first_data["vocabulary"]) >= 1
    assert len(first_data["quizzes"]) >= 1

    # Second call returns cached version ID
    second = client.post(
        f"/api/v1/articles/{article.id}/generate",
        headers=headers,
        json={"cefr_level": "A2"},
    )
    assert second.status_code == 200
    assert second.json()["id"] == first_data["id"]

    # Failing adapter logs failure visibly for admin
    class FailingAdapter(AIProviderAdapter):
        provider_name = "broken"
        model_name = "broken-model"

        def generate_lesson(self, **_kwargs: object) -> AIProviderResponse:
            raise AIProviderError("Simulated upstream outage")

    with pytest.raises(AppError):
        AIGenerationService(db_session, adapter=FailingAdapter()).generate_or_get_version(
            article_id=article.id,
            cefr_level=CEFRLevel.C2,
        )

    failures_resp = client.get("/api/v1/admin/ai-failures", headers=admin_headers)
    assert failures_resp.status_code == 200
    assert any(item["cefr_level"] == "C2" for item in failures_resp.json())

    # Budget limit blocks paid generation when exceeded
    db_session.add(
        ArticleVersion(
            article_id=article.id,
            cefr_level="C1",
            generation_status="completed",
            ai_provider="openai_compatible",
            ai_model="expensive-model",
            prompt_version="v1.0.0",
            estimated_cost_usd=25.0,
            generated_at=datetime.now(UTC),
        )
    )
    db_session.commit()

    class PaidAdapter(MockAIAdapter):
        def __init__(self) -> None:
            super().__init__(model_name="paid-model")
            self.provider_name = "openai_compatible"

    with pytest.raises(AppError) as exc_info:
        AIGenerationService(db_session, adapter=PaidAdapter()).generate_or_get_version(
            article_id=article.id,
            cefr_level=CEFRLevel.B2,
        )
    assert "budget" in exc_info.value.detail.lower()


def test_evaluation_dataset_passes_schema_and_quality_checks() -> None:
    dataset_path = (
        Path(__file__).resolve().parents[1] / "app" / "integrations" / "ai" / "eval_dataset.json"
    )
    samples = json.loads(dataset_path.read_text(encoding="utf-8"))
    adapter = MockAIAdapter()

    for sample in samples:
        level = CEFRLevel(sample["target_level"])
        prompt = render_lesson_prompt(
            prompt_version="v1.0.0",
            cefr_level=level,
            source_name=sample["source_name"],
            title=sample["title"],
            excerpt=sample["excerpt"],
        )
        response = adapter.generate_lesson(
            title=sample["title"],
            excerpt=sample["excerpt"],
            source_name=sample["source_name"],
            target_level=level,
            prompt_version="v1.0.0",
            prompt_text=prompt,
        )
        validate_lesson_quality(response.lesson)
        assert len(response.lesson.adapted_content.split()) >= sample["expected_min_words"]
        assert len(response.lesson.vocabulary) >= sample["expected_min_vocab"]
        assert len(response.lesson.quiz) >= sample["expected_min_quizzes"]
