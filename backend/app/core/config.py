"""Application settings loaded from environment variables."""

import json
import secrets
from functools import lru_cache
from typing import Annotated

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_DEV_FALLBACK_KEY = secrets.token_urlsafe(32)


class Settings(BaseSettings):
    """Runtime configuration for API, Celery workers, and integrations."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "English News Learning Platform"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    debug: bool = False

    secret_key: str = ""
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    rate_limit_auth_per_minute: int = 20
    rate_limit_ai_per_minute: int = 10

    first_admin_email: str = ""
    first_admin_password: str = ""

    database_url: str = "sqlite+pysqlite:///./english_news_dev.db"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    news_poll_interval_seconds: int = 1800
    crawl_timeout_seconds: int = 15
    crawl_max_bytes: int = 1_048_576
    crawl_user_agent: str = "EnglishNewsLearningBot/1.0 (+https://example.invalid/bot)"

    ai_provider: str = "mock"
    ai_model: str = "mock-cefr-v1"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: str = ""
    ai_timeout_seconds: int = 45
    ai_max_retries: int = 3
    ai_prompt_version: str = "v1.0.0"
    ai_daily_budget_usd: float = 10.0

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Support comma-separated or JSON-encoded CORS origins in environment variables."""
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(origin).strip() for origin in parsed if str(origin).strip()]
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def validate_secret_key(self) -> "Settings":
        """Ensure a strong secret key is provided outside local development/testing."""
        if not self.secret_key:
            if self.app_env.lower() in {"development", "test", "testing"}:
                self.secret_key = _DEV_FALLBACK_KEY
            else:
                raise ValueError("SECRET_KEY must be set in non-development environments.")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
