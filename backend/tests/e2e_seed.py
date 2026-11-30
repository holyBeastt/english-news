"""Seed an isolated SQLite database for Playwright end-to-end tests."""

import os
from datetime import UTC, datetime
from pathlib import Path

from alembic.config import Config

from alembic import command
from app.core.config import get_settings
from app.db.session import get_engine, get_session_factory
from app.models.news import NewsArticle, NewsSource


def seed_e2e_database(db_path: Path) -> None:
    """Create schema via Alembic and seed initial news articles for E2E flows."""
    if db_path.exists():
        db_path.unlink()

    db_url = f"sqlite+pysqlite:///{db_path}"
    os.environ["DATABASE_URL"] = db_url
    os.environ["APP_ENV"] = "test"
    os.environ["AI_PROVIDER"] = "mock"
    get_settings.cache_clear()
    get_engine.cache_clear()

    backend_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    command.upgrade(cfg, "head")

    session_factory = get_session_factory(db_url)
    with session_factory() as db:
        source = NewsSource(
            name="Global Science Wire",
            feed_url="https://example.org/science-wire.xml",
            source_type="rss",
            allowed_domains=["example.org"],
            attribution_text="Global Science Wire",
            enabled=True,
        )
        db.add(source)
        db.flush()

        db.add_all(
            [
                NewsArticle(
                    source_id=source.id,
                    title="Cities Expand Solar Microgrids for Clean Resilience",
                    canonical_url="https://example.org/articles/solar-microgrids",
                    summary="Urban planners add local solar storage for clinics and schools.",
                    permitted_excerpt=(
                        "Municipal teams installed neighborhood solar batteries to protect "
                        "clinics and transit networks during summer heat waves."
                    ),
                    author="E. Carter",
                    published_at=datetime.now(UTC),
                    content_hash="e2e-solar-microgrids-1",
                    estimated_cefr_level="B1",
                    suitability_status="approved",
                ),
                NewsArticle(
                    source_id=source.id,
                    title="Public Libraries Launch Open Evening Language Clubs",
                    canonical_url="https://example.org/articles/library-clubs",
                    summary="Neighborhood libraries host free weekly reading circles.",
                    permitted_excerpt=(
                        "Volunteers organize friendly reading circles where adult learners "
                        "discuss current stories and practice new vocabulary."
                    ),
                    author="H. Nguyen",
                    published_at=datetime.now(UTC),
                    content_hash="e2e-library-clubs-2",
                    estimated_cefr_level="A2",
                    suitability_status="approved",
                ),
            ]
        )
        db.commit()


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[1] / ".e2e_test.db"
    target = Path(os.environ.get("E2E_DB_PATH") or default_path)
    seed_e2e_database(target)
    print(f"Seeded E2E database at {target}")
