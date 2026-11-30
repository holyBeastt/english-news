# AI-Powered English News Learning Platform

A responsive web platform that ingests permitted news feeds, normalizes and deduplicates article metadata, estimates CEFR levels (`A1`–`C2`), generates learner-adapted versions on demand, extracts vocabulary, builds reading-comprehension quizzes, and tracks learner progress.

## Architecture Overview

- **Monorepo & Modular Monolith:** Single GitHub repository with `frontend/`, `backend/`, `infrastructure/`, `.github/`, and `docs/`.
- **Web Frontend:** Next.js + TypeScript + Tailwind CSS (`frontend/`).
- **Backend API & Workers:** Python 3.11 + FastAPI + SQLAlchemy + Alembic + Celery (`backend/`).
- **Data & Queueing:** PostgreSQL (source of truth) and Redis (Celery broker & caching).
- **AI & News Adapters:** Provider-agnostic interfaces under `backend/app/integrations/` (`ai/` and `news/`), keeping vendor/provider choices out of business logic.
- **Containers & Deployment:** Docker + Docker Compose for local development and Linux VPS / container host deployment via GHCR and GitHub Actions.

See [docs/project-plan.md](docs/project-plan.md) and [docs/architecture.md](docs/architecture.md) for full details.

## Quick Start (Docker Compose)

1. Copy environment variables:
   ```bash
   cp .env.example .env
   ```
2. Build and start services:
   ```bash
   docker compose up --build -d
   ```
3. Check service status and follow logs:
   ```bash
   docker compose ps
   docker compose logs -f api worker
   ```
4. Apply database migrations:
   ```bash
   docker compose exec api alembic upgrade head
   ```
5. Access the services:
   - Frontend: http://localhost:3000
   - Backend API docs: http://localhost:8000/docs
   - Backend health check: http://localhost:8000/api/v1/health
6. Run tests inside Docker:
   ```bash
   docker compose exec api pytest
   ```
7. Stop services:
   ```bash
   docker compose down
   ```

## Local Development (Without Docker)

See [docs/development-setup.md](docs/development-setup.md) for running the FastAPI backend in a Python 3.11 virtual environment and the Next.js frontend with Node 24.

## Documentation

- [Project Plan](docs/project-plan.md)
- [Architecture](docs/architecture.md)
- [Database Design](docs/database-design.md)
- [API Conventions](docs/api-conventions.md)
- [Development Setup](docs/development-setup.md)
- [Deployment & Backups](docs/deployment.md)
- [Architecture Decisions](docs/decisions/0001-monorepo-and-modular-monolith.md)
- [Open Decisions Log](docs/decisions/0002-open-decisions-log.md)
# english-news
# english-news
# english-news
