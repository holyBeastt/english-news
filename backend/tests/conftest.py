"""Shared Pytest fixtures with isolated database and FastAPI TestClient."""

import uuid
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.user import User, UserProfile


@pytest.fixture
def db_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[Session, None, None]:
    """Provide an isolated SQLite database session per test."""
    db_file = tmp_path / "test_app.db"
    db_url = f"sqlite+pysqlite:///{db_file}"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-at-least-32-characters-long")
    monkeypatch.setenv("AI_PROVIDER", "mock")
    get_settings.cache_clear()
    rate_limiter.reset()

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()
        get_settings.cache_clear()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to the isolated test database."""
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_headers(db_session: Session) -> dict[str, str]:
    """Create an admin user and return Authorization bearer headers."""
    admin = User(
        id=uuid.uuid4(),
        email="admin@example.com",
        password_hash=hash_password("AdminStrongPass123!"),
        role="admin",
        is_active=True,
    )
    profile = UserProfile(user=admin, display_name="Admin", cefr_level="C1")
    db_session.add(admin)
    db_session.add(profile)
    db_session.commit()
    token = create_access_token(admin.id, admin.role)
    return {"Authorization": f"Bearer {token}"}
