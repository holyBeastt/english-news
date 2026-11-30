# Architecture Overview

## System Context

The platform follows a **modular monolith** architecture inside a single GitHub monorepo:

- **Web Frontend (`frontend/`):** Next.js App Router + TypeScript + Tailwind CSS.
- **Backend API & Workers (`backend/`):** Python 3.11 + FastAPI + SQLAlchemy 2.0 + Alembic + Celery.
- **Database & Broker:** PostgreSQL (source of truth) and Redis (Celery broker, result store, rate-limit/cache state).

## Runtime Services

| Service | Container / Process | Responsibility |
|---|---|---|
| `frontend` | Next.js Node server | Responsive web UI, SSR/client rendering |
| `api` | FastAPI + Uvicorn | Versioned REST API (`/api/v1`), OpenAPI docs |
| `worker` | Celery worker | Executes asynchronous news ingestion and AI tasks |
| `beat` | Celery Beat | Schedules periodic ingestion polling |
| `postgres` | PostgreSQL 16 | Persistent relational store (private network only) |
| `redis` | Redis 7 | Task broker and cache (private network only) |
| `proxy` | Caddy (production) | TLS termination, HTTPS reverse proxy, security headers |

## Module Boundaries Inside `backend/app/`

- `api/v1/`: HTTP route handlers, request/response parsing, dependency injection.
- `core/`: Settings, structured logging, correlation ID middleware, rate limiter, password hashing (Argon2id), JWT tokens.
- `db/`: SQLAlchemy engine, session factory, declarative base.
- `models/`: ORM entities (`users`, `news_sources`, `news_articles`, `article_versions`, `vocabularies`, `quizzes`, `user_progress`, `crawl_jobs`).
- `schemas/`: Typed Pydantic v2 request/response and AI structured-output schemas.
- `repositories/`: Database query and persistence encapsulation.
- `services/`: Business logic orchestration (auth, ingestion, AI generation, quizzes, vocabulary, progress).
- `integrations/news/`: News source adapters (RSS/Atom via `feedparser`, licensed JSON APIs) and SSRF-safe HTTP fetcher.
- `integrations/ai/`: Provider-agnostic AI adapter interface (`mock`, `openai_compatible`), versioned prompts, quality validator.
- `tasks/`: Celery application, Beat schedule, and asynchronous worker tasks.

## Copyright, Safety, and AI Principles

- Ingestion is restricted to explicitly configured, permitted `news_sources`.
- Outbound URL fetching validates hostnames, resolves DNS, blocks private/loopback/link-local/reserved IPs, restricts redirects, and checks content types and byte limits.
- Every article retains publisher attribution, canonical URL, and link to the original source.
- CEFR difficulty labels are clearly presented as AI estimates (not official certifications), and AI outputs are generated on demand and cached by `(article_id, cefr_level, model, prompt_version)`.
