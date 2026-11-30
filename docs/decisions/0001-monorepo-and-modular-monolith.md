# ADR-0001: Monorepo and Modular Monolith for MVP

- **Status:** Accepted
- **Date:** 2026-11-30

## Context

The platform requires a responsive web frontend, a REST API, scheduled news ingestion workers, asynchronous AI processing workers, PostgreSQL persistence, and Redis queueing.

## Decision

1. Use a **single GitHub monorepo** (`english-news-platform`) containing `frontend/`, `backend/`, `infrastructure/`, `.github/`, and `docs/`.
2. Structure `backend/` as a **modular monolith** sharing domain models, Alembic migrations, schemas, and repositories.
3. Run `api`, `worker`, and `beat` as **separate containers** built from the shared backend image so workloads can scale independently without duplicating data models.

## Consequences

- Atomic pull requests across API, database migrations, frontend, and CI/CD.
- Simpler local onboarding (`docker compose up --build -d`) and lower operational overhead than microservices/Kubernetes.
- Clear internal module boundaries (`integrations/news`, `integrations/ai`, `services`, `repositories`) allow extracting a separate service later if scale requires it.
