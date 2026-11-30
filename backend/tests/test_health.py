"""Tests for health endpoints and Alembic schema migrations."""

from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect

from alembic import command
from app.core.config import get_settings


def test_liveness_returns_ok_and_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "api"
    assert "X-Request-ID" in response.headers


def test_readiness_verifies_database(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["database"] == "ok"


def test_alembic_upgrade_creates_all_expected_tables(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "alembic_check.db"
    db_url = f"sqlite+pysqlite:///{db_file}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()

    alembic_ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    alembic_dir = Path(__file__).resolve().parents[1] / "alembic"
    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str(alembic_dir))
    command.upgrade(cfg, "head")

    engine = create_engine(db_url)
    table_names = set(inspect(engine).get_table_names())
    engine.dispose()
    get_settings.cache_clear()

    expected = {
        "users",
        "user_profiles",
        "news_sources",
        "news_articles",
        "article_versions",
        "vocabularies",
        "article_vocabularies",
        "quizzes",
        "quiz_options",
        "user_vocabularies",
        "user_progress",
        "crawl_jobs",
        "audit_logs",
    }
    assert expected.issubset(table_names)
