"""Security hardening tests covering rate limits, secret validation, JWT checks, and isolation."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.core.security import TokenKind, create_token
from app.models.learning import Vocabulary
from app.models.news import NewsArticle, NewsSource


def test_production_requires_explicit_secret_key() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="production", secret_key="")


def test_comma_separated_cors_origins_env_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com, https://staging.example.com")
    settings = Settings(app_env="development")
    assert settings.cors_origins == ["https://app.example.com", "https://staging.example.com"]


def test_auth_rate_limiting_enforces_429(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MINUTE", "2")
    get_settings.cache_clear()
    rate_limiter.reset()

    for _ in range(2):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "wrong-password"},
        )
        assert resp.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "wrong-password"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "rate_limit_exceeded"


def test_expired_token_and_cross_user_isolation(
    client: TestClient,
    db_session: Session,
) -> None:
    expired = create_token(
        subject="00000000-0000-0000-0000-000000000001",
        kind=TokenKind.ACCESS,
        expires_delta=timedelta(minutes=-5),
    )
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert resp.status_code == 401
    assert resp.json()["code"] == "invalid_token"

    # Seed one vocabulary entry
    vocab = Vocabulary(
        word="resilience",
        lemma="resilience",
        part_of_speech="noun",
        phonetic="/rɪˈzɪliəns/",
    )
    db_session.add(vocab)
    db_session.commit()

    user_a = client.post(
        "/api/v1/auth/register",
        json={"email": "usera@example.com", "password": "StrongPassword123!"},
    ).json()
    user_b = client.post(
        "/api/v1/auth/register",
        json={"email": "userb@example.com", "password": "StrongPassword123!"},
    ).json()

    headers_a = {"Authorization": f"Bearer {user_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['access_token']}"}

    save_a = client.post(
        f"/api/v1/vocabulary/{vocab.id}/save",
        headers=headers_a,
        json={"status": "saved"},
    )
    assert save_a.status_code == 200

    # User B does not see or delete User A's saved vocabulary
    list_b = client.get("/api/v1/vocabulary", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json() == []

    del_b = client.delete(f"/api/v1/vocabulary/{vocab.id}", headers=headers_b)
    assert del_b.status_code == 404


def test_ai_generation_rate_limit(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RATE_LIMIT_AI_PER_MINUTE", "1")
    get_settings.cache_clear()
    rate_limiter.reset()

    source = NewsSource(
        name="Rate Limit Test Feed",
        feed_url="https://example.org/rate-limit.xml",
        source_type="rss",
        allowed_domains=["example.org"],
        attribution_text="Rate Limit Test Feed",
        enabled=True,
    )
    db_session.add(source)
    db_session.flush()
    article = NewsArticle(
        source_id=source.id,
        title="Sample Story for Rate Limit",
        canonical_url="https://example.org/articles/rate-limit-story",
        summary="Short summary for rate limit verification.",
        permitted_excerpt="Short excerpt for rate limit verification.",
        published_at=datetime.now(UTC),
        content_hash="rate-limit-hash",
        suitability_status="approved",
    )
    db_session.add(article)
    db_session.commit()

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "ratelimit@example.com", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    first = client.post(
        f"/api/v1/articles/{article.id}/generate",
        headers=headers,
        json={"cefr_level": "B1"},
    )
    assert first.status_code == 200

    second = client.post(
        f"/api/v1/articles/{article.id}/generate",
        headers=headers,
        json={"cefr_level": "B2"},
    )
    assert second.status_code == 429
    assert second.json()["code"] == "rate_limit_exceeded"
