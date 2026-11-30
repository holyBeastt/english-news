# AI-Powered English News Learning Platform
## Project plan, architecture, DevOps roadmap, and AI coding prompt

**Version:** 1.0  
**Date:** 2026-11-30  
**Repository host:** GitHub  
**Cloud assumption:** Cloud-provider agnostic; Docker-based deployment to a Linux VPS or a container hosting provider.  
**Important:** GitHub is used for source control, CI/CD, and container image hosting (GitHub Container Registry). GitHub itself is not a general-purpose host for a FastAPI backend, PostgreSQL, Redis, or background workers.

---

# 1. Product vision

Build a responsive web application, followed later by Android/iOS apps, that helps people learn English through current news.

The platform should:

1. Collect news metadata from permitted RSS feeds, news APIs, and publisher-approved sources.
2. Deduplicate articles and retain source attribution and canonical URLs.
3. Estimate each article's CEFR level (A1–C2).
4. Generate learner-friendly versions at selected levels.
5. Extract useful vocabulary, definitions, examples, and pronunciation information.
6. Generate reading-comprehension quizzes.
7. Let users save articles and vocabulary and track learning progress.
8. Support a responsive website first; add mobile apps after validating the web MVP.

## Product principles

- Respect publishers' copyright, terms of service, robots rules, and API licenses.
- Do not assume that publicly accessible content can be republished.
- Prefer storing metadata, headlines, permitted excerpts, links, and independently generated learning material.
- Keep the original publisher and article URL visible.
- Treat AI-generated CEFR labels and learning content as estimates that require quality checks.
- Keep AI processing asynchronous so user-facing API requests remain responsive.
- Avoid generating all six CEFR versions for every article by default; generate on demand and cache results.

---

# 2. Recommended technology stack

| Area | Technology | Notes |
|---|---|---|
| Web frontend | Next.js + TypeScript | Responsive web app |
| UI styling | Tailwind CSS | Reusable design system |
| Backend API | Python + FastAPI | REST API and OpenAPI |
| Database | PostgreSQL | Primary persistent data |
| ORM/migrations | SQLAlchemy + Alembic | Database access and schema migrations |
| Background jobs | Celery | Asynchronous processing |
| Queue/cache | Redis | Celery broker and caching |
| News ingestion | Python, feedparser, provider APIs | RSS and licensed APIs |
| Content extraction | Source-specific adapters; readability tooling where permitted | Respect publisher restrictions |
| AI | LLM provider API behind an adapter | Classification, simplification, vocabulary, quizzes |
| Testing | Pytest, Vitest, Playwright | Backend, frontend, end-to-end |
| Containers | Docker | Consistent runtime |
| Local orchestration | Docker Compose | Local development |
| CI/CD | GitHub Actions | Test, build, scan, deploy |
| Container registry | GitHub Container Registry (GHCR) | Store versioned images |
| Deployment | Linux VPS using Docker Compose, or another Docker-compatible host | Provider-independent |
| Reverse proxy/TLS | Caddy or Nginx | HTTPS and routing |
| Infrastructure | Terraform (optional initially) | Reproducible infrastructure |
| Monitoring | OpenTelemetry + Sentry or provider-neutral logs/metrics | Errors and performance |

## Architecture choices

- Start with a **modular monolith**: one FastAPI codebase divided into clear modules.
- Run API, Celery worker, and Celery Beat as separate containers/processes.
- Use one PostgreSQL database and one Redis instance for the MVP.
- Keep AI-provider and news-provider integrations behind interfaces/adapters to avoid vendor lock-in.
- Do not introduce Kubernetes or microservices for the MVP.

---

# 3. High-level architecture

```mermaid
flowchart TD
    U[Web users] --> FE[Next.js web app]
    M[Future mobile app] --> API[FastAPI REST API]
    FE --> API

    API --> DB[(PostgreSQL)]
    API --> R[(Redis)]
    API --> OBJ[(Object storage - optional)]

    BEAT[Celery Beat scheduler] --> R
    R --> CW[News ingestion worker]
    R --> AW[AI processing worker]

    CW --> RSS[RSS feeds / licensed news APIs]
    CW --> DB
    AW --> LLM[LLM provider adapter]
    AW --> DB

    API --> OBS[Logs / metrics / error tracking]
    CW --> OBS
    AW --> OBS
```

## Main runtime services

| Service | Responsibility |
|---|---|
| `frontend` | Next.js website |
| `api` | FastAPI endpoints |
| `worker` | Executes crawl and AI tasks |
| `beat` | Schedules recurring tasks |
| `postgres` | Persistent relational database |
| `redis` | Queue broker and cache |
| `proxy` | HTTPS reverse proxy in VPS deployment |

For local development, Docker Compose runs the services. In production, the same images can be deployed to a Linux VPS or another Docker-compatible platform.

---

# 4. Suggested repository structure

Use a GitHub monorepo for the MVP.

```text
english-news-platform/
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── lib/
│   │   └── services/
│   ├── public/
│   ├── tests/
│   ├── Dockerfile
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── integrations/
│   │   │   ├── news/
│   │   │   └── ai/
│   │   ├── tasks/
│   │   └── main.py
│   ├── tests/
│   ├── alembic/
│   ├── Dockerfile
│   └── pyproject.toml
│
├── infrastructure/
│   ├── docker/
│   ├── deploy/
│   └── terraform/              # Optional initially
│
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── publish-images.yml
│   │   └── deploy.yml
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
│
├── docs/
│   ├── architecture.md
│   ├── database-design.md
│   ├── api-conventions.md
│   ├── development-setup.md
│   ├── deployment.md
│   └── decisions/
│
├── docker-compose.yml
├── docker-compose.prod.yml
├── .env.example
├── .gitignore
├── .dockerignore
├── Makefile
└── README.md
```

Keep crawler and AI processing as separate application modules initially, but execute them in separate worker containers. This avoids unnecessary duplicated code while allowing independent scaling.

---

# 5. Docker and local development

Docker should be part of the initial setup, not postponed until deployment.

## Required containers

| Container | Purpose |
|---|---|
| `frontend` | Next.js |
| `api` | FastAPI |
| `worker` | Celery worker |
| `beat` | Celery scheduler |
| `postgres` | PostgreSQL |
| `redis` | Redis |

A reverse proxy can be added for production. Do not expose PostgreSQL or Redis publicly.

## Required Docker practices

- Use multi-stage builds where practical.
- Use non-root users in application containers.
- Pin base image versions and dependencies.
- Add `.dockerignore`.
- Add health checks.
- Keep secrets out of images and source control.
- Use persistent volumes for local PostgreSQL data.
- Run application processes in the foreground.
- Use separate development and production configurations.
- Avoid development servers and hot reload in production.
- Scan built images for vulnerabilities.

## Local developer commands

Document and support commands equivalent to:

```bash
# Start the development environment
docker compose up --build -d

# View service status
docker compose ps

# Follow logs
docker compose logs -f api worker

# Run backend tests
docker compose exec api pytest

# Apply database migrations
docker compose exec api alembic upgrade head

# Stop services
docker compose down

# Stop services and remove local database volume (destructive)
docker compose down -v
```

The application should provide a useful `.env.example`. Never commit the real `.env` file.

---

# 6. GitHub workflow and branching

Use GitHub for source control, pull requests, issue tracking, CI/CD, and GHCR.

## Branch strategy

| Branch | Purpose |
|---|---|
| `main` | Production-ready code |
| `develop` | Integration branch, if the team needs it |
| `feature/<name>` | New features |
| `fix/<name>` | Non-urgent bug fixes |
| `hotfix/<name>` | Urgent production fixes |

For a solo developer, a simpler `main` + short-lived feature branches is also acceptable. Do not maintain a `develop` branch unless it provides a real staging/release benefit.

## Pull request process

1. Create a feature branch from the agreed base branch.
2. Implement a small, focused change.
3. Add or update tests.
4. Run formatting, linting, type checks, and tests locally.
5. Open a pull request.
6. Require CI checks to pass.
7. Review the change and merge.
8. Deploy automatically to staging or manually to production according to the release policy.

Use Conventional Commits where practical:

```text
feat: add RSS source integration
fix: prevent duplicate article ingestion
test: add CEFR classification tests
docs: document local Docker setup
ci: add container image publishing workflow
```

---

# 7. CI/CD with GitHub Actions and GHCR

GitHub Actions should validate every pull request. GHCR should store immutable, versioned Docker images.

## CI pipeline

Trigger on pull requests and pushes to maintained branches.

### Backend checks

- Ruff formatting and linting.
- Pytest unit tests.
- Integration tests with PostgreSQL and Redis service containers.
- Type checking (MyPy or Pyright) as the codebase matures.
- Migration consistency checks.

### Frontend checks

- ESLint.
- TypeScript check.
- Unit/component tests.
- Production build.
- Playwright smoke tests where appropriate.

### Security checks

- Dependency vulnerability scanning.
- Secret scanning through GitHub's available repository features.
- Docker image scanning (for example, Trivy).
- Review dependency and GitHub Actions updates.
- Pin third-party GitHub Actions to reviewed commit SHAs for stronger supply-chain security.

### CI acceptance rule

A pull request must not be mergeable when required checks fail. Protect `main` with branch protection or a ruleset.

## CD pipeline

Recommended flow:

```mermaid
flowchart TD
    A[Pull request] --> B[Lint and type checks]
    B --> C[Unit and integration tests]
    C --> D[Build Docker images]
    D --> E[Security scan]
    E --> F[Merge to main]
    F --> G[Build release images]
    G --> H[Push images to GHCR]
    H --> I[Deploy to staging]
    I --> J[Smoke tests]
    J --> K[Manual production approval]
    K --> L[Deploy production]
    L --> M[Post-deployment health check]
```

## Image tagging

Use immutable tags, such as:

```text
ghcr.io/<github-owner>/english-news-api:<git-sha>
ghcr.io/<github-owner>/english-news-frontend:<git-sha>
```

Optionally also publish a release tag such as `v1.0.0`. Avoid deploying production using only a mutable `latest` tag.

## GitHub Actions permissions and secrets

- Use the minimum required `permissions` for each workflow.
- Use `GITHUB_TOKEN` to publish to GHCR when possible.
- Store deployment credentials in GitHub Environments, not in repository files.
- Prefer short-lived identity/OIDC authentication if the deployment host supports it.
- Do not expose production secrets to pull requests from forks.
- Require approval for production deployment.

## Deployment target

GitHub is not itself a general-purpose runtime for FastAPI, PostgreSQL, Redis, and Celery workers.

For a straightforward Docker deployment, choose one of:

1. **Linux VPS:** GitHub Actions publishes images to GHCR; a deployment job connects securely to the VPS and runs the new image versions with Docker Compose.
2. **Docker-compatible application host:** Deploy the GHCR images using that provider's deployment mechanism.
3. **Static-only frontend hosting:** GitHub Pages can host a static frontend, but it cannot host the FastAPI backend, database, Redis, or workers.

Choose the actual host before writing the production deployment workflow. Do not hard-code provider-specific deployment steps before this decision.

---

# 8. Database design

Use PostgreSQL. Use UUID primary keys, UTC timestamps, appropriate unique constraints, indexes, and foreign keys.

Suggested initial tables:

| Table | Example fields | Purpose |
|---|---|---|
| `users` | id, email, password_hash, created_at | User accounts |
| `user_profiles` | user_id, cefr_level, preferences | Learning preferences |
| `news_sources` | id, name, feed_url, source_type, enabled | Source configuration |
| `news_articles` | id, source_id, title, canonical_url, summary, published_at, content_hash | Article metadata |
| `article_versions` | id, article_id, cefr_level, content, generation_status | Adapted content |
| `vocabularies` | id, word, lemma, part_of_speech | Vocabulary entries |
| `article_vocabularies` | article_version_id, vocabulary_id, definition, example | Article vocabulary |
| `quizzes` | id, article_version_id, question, question_type | Questions |
| `quiz_options` | id, quiz_id, text, is_correct | Answer options |
| `user_vocabularies` | user_id, vocabulary_id, status, saved_at | Saved vocabulary |
| `user_progress` | id, user_id, article_version_id, score, completed_at | Reading progress |
| `crawl_jobs` | id, source_id, status, started_at, finished_at | Crawl observability |

## Important data rules

- Store one canonical article record and multiple CEFR versions in `article_versions`.
- Add a unique constraint for normalized canonical URLs, with source-aware handling where needed.
- Use content hashes to detect duplicate content.
- Store the original publisher URL and attribution.
- Track AI model/provider, prompt version, generation timestamp, and processing status.
- Keep generated content versioned so it can be regenerated and evaluated.
- Use transactions for related writes.
- Add indexes based on actual query patterns.
- Use Alembic migrations; do not modify production schema manually.

---

# 9. News ingestion and AI pipeline

## Ingestion stages

1. Schedule source polling.
2. Fetch RSS/API entries using source-specific adapters.
3. Normalize metadata and canonical URLs.
4. Check terms, source configuration, and permitted content access.
5. Detect duplicates.
6. Save article metadata and source attribution.
7. Queue eligible items for processing.
8. Record success, failure, retry count, and error details.

## AI processing stages

1. Validate the input and permitted text.
2. Detect language and assess whether the article is suitable for learners.
3. Estimate CEFR level.
4. Extract useful vocabulary and phrases.
5. Generate a requested CEFR version.
6. Generate comprehension questions and answer explanations.
7. Validate structured output against Pydantic schemas.
8. Run quality checks (length, factual consistency, vocabulary suitability, answer validity).
9. Save output with model and prompt version metadata.
10. Retry transient failures with bounded exponential backoff.

## Cost and quality controls

- Generate versions on demand rather than generating A1–C2 for every article.
- Cache results by article ID, target level, model, and prompt version.
- Set token and cost budgets.
- Rate-limit external API calls.
- Keep prompts in version-controlled files.
- Use structured JSON output and schema validation.
- Maintain a manually reviewed evaluation dataset.
- Do not present estimated CEFR levels as official language certification.
- Avoid sending personal user data to the AI provider unless necessary and disclosed.

## Suggested initial AI output schema

```json
{
  "cefr_level": "B1",
  "short_summary": "A short learner-friendly summary.",
  "adapted_title": "A clear title for the learner.",
  "adapted_content": "The adapted article text.",
  "vocabulary": [
    {
      "word": "improve",
      "part_of_speech": "verb",
      "definition": "To make something better.",
      "example": "The new system can improve learning."
    }
  ],
  "quiz": [
    {
      "question": "What is the main idea?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_option": 1,
      "explanation": "The article explains..."
    }
  ]
}
```

Validate all generated data. The schema is an example and should be implemented as typed Pydantic models.

---

# 10. API design

Use versioned REST endpoints.

Initial endpoint groups:

```text
/api/v1/auth
/api/v1/users
/api/v1/news
/api/v1/articles
/api/v1/vocabulary
/api/v1/quizzes
/api/v1/progress
/api/v1/admin/sources
/api/v1/admin/crawl-jobs
```

Example endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register` | Register |
| POST | `/api/v1/auth/login` | Login |
| GET | `/api/v1/news` | List/filter news |
| GET | `/api/v1/articles/{id}` | Article details |
| GET | `/api/v1/articles/{id}/versions/{level}` | Get CEFR version |
| POST | `/api/v1/articles/{id}/generate` | Request generation |
| GET | `/api/v1/vocabulary` | List vocabulary |
| POST | `/api/v1/vocabulary/{id}/save` | Save a word |
| POST | `/api/v1/quizzes/{id}/submit` | Submit quiz |
| GET | `/api/v1/progress/me` | Learning progress |

Use pagination, input validation, consistent error responses, authentication, authorization, and rate limiting.

---

# 11. Security and operational requirements

Implement these before public launch:

- Password hashing with Argon2id or another suitable modern password hashing algorithm.
- Secure session or token handling.
- HTTPS everywhere.
- CORS allowlist.
- Input validation and output encoding.
- Rate limiting on authentication and AI-generation endpoints.
- Protection against SSRF in URL fetching and content extraction.
- Restrict crawler destinations to approved sources; block private/internal IP ranges and unsafe redirects.
- Keep secrets in deployment-host secret storage.
- Least-privilege database users.
- Database backups and tested restore procedures.
- Dependency and container vulnerability scanning.
- Audit logs for administrative operations.
- Privacy policy and data deletion process.
- User consent and clear disclosure for AI-generated content.

Do not expose Redis, PostgreSQL, Docker daemon, or internal administration endpoints to the public internet.

## Monitoring

Track:

- API request count, latency, and error rate.
- Worker queue depth and task duration.
- Crawl success/failure rate per source.
- AI generation latency and failure rate.
- AI token usage and estimated cost.
- Database connection count and storage.
- Redis memory and queue health.
- Deployment and application version.

Use structured logs with correlation/request IDs. Never log passwords, access tokens, API keys, or unnecessary personal data.

---

# 12. Development roadmap

Suggested schedule for one developer. Actual duration depends on experience, scope, and external service setup.

| Phase | Estimated duration | Deliverable |
|---|---:|---|
| 0. Requirements and design | 2–3 days | Requirements, architecture, initial UI flow |
| 1. Repository and Docker | 3–4 days | Monorepo and local environment |
| 2. GitHub CI | 2–3 days | Automated checks and image build |
| 3. Backend and database | 1 week | FastAPI, PostgreSQL, migrations, auth |
| 4. News ingestion | 1 week | RSS/API ingestion, deduplication |
| 5. AI pipeline | 1–2 weeks | CEFR, adapted article, vocabulary, quiz |
| 6. Web frontend | 1–2 weeks | News feed, reader, learning UI |
| 7. User progress | 4–5 days | Saved words, quiz results, progress |
| 8. Staging and deployment | 3–5 days | GHCR and Docker-based deployment |
| 9. QA and hardening | 1 week | E2E, security, performance, backups |
| 10. Mobile application | Later | React Native app using the same API |

## Phase 0 – Requirements and design

- Define target learners and MVP features.
- Decide which news sources are permitted.
- Define CEFR behavior.
- Create user journeys and wireframes.
- Confirm deployment target and budget.
- Write architecture decisions.

## Phase 1 – Repository and Docker

- Create GitHub repository.
- Create frontend and backend skeletons.
- Create Dockerfiles.
- Create Docker Compose.
- Start PostgreSQL and Redis.
- Add health endpoints.
- Verify a clean clone can start the application.

## Phase 2 – CI

- Add lint, format, type-check and test jobs.
- Add frontend build.
- Add Docker build.
- Add security scans.
- Configure branch protection.
- Verify failing tests block merges.

## Phase 3 – Backend and database

- Create SQLAlchemy models.
- Create Alembic migrations.
- Implement authentication.
- Implement news list/detail APIs.
- Implement admin source configuration.
- Add API tests.

## Phase 4 – News ingestion

- Integrate two or three permitted sources.
- Implement scheduled polling.
- Normalize metadata and canonical URLs.
- Implement deduplication.
- Track crawl jobs and failures.

## Phase 5 – AI processing

- Add AI provider abstraction.
- Implement CEFR estimation.
- Implement level-specific adaptation.
- Implement vocabulary extraction.
- Implement quiz generation.
- Add validation, retries, caching, and cost tracking.

## Phase 6 – Website

- Build registration/login.
- Build news feed and filters.
- Build article reader.
- Add CEFR level selector.
- Add vocabulary interactions.
- Add quizzes and progress UI.

## Phase 7 – Deployment

- Build and publish images to GHCR.
- Configure staging host.
- Configure secrets.
- Deploy with pinned image tags.
- Run migrations safely.
- Run smoke tests.
- Configure production approval.
- Configure backups and monitoring.

---

# 13. MVP acceptance criteria

The MVP is ready for initial users when:

- [ ] A new developer can start the local environment using documented Docker commands.
- [ ] CI runs on every pull request.
- [ ] Backend and frontend tests pass.
- [ ] At least two permitted news sources can be ingested.
- [ ] Duplicate articles are not repeatedly inserted.
- [ ] Every displayed article links to its original source.
- [ ] Users can register and log in securely.
- [ ] Users can browse articles by CEFR level.
- [ ] A user can request an adapted article version.
- [ ] Vocabulary and quizzes are generated and validated.
- [ ] Users can save vocabulary and track quiz results.
- [ ] AI failures are retried safely and visible to administrators.
- [ ] AI usage and costs can be monitored.
- [ ] A staging deployment can be performed from GitHub Actions.
- [ ] Production deployment has an approval gate.
- [ ] Database backup and restore procedures are documented and tested.
- [ ] Copyright, source attribution, privacy, and terms-of-use requirements are reviewed.

---

# 14. Decisions to make before production

These decisions should be recorded in `docs/decisions/`:

1. Which publishers and APIs are permitted?
2. Will the app store only metadata and generated learning material, or licensed full text?
3. Which AI provider and model will be used?
4. Which Linux VPS or Docker-compatible host will run production?
5. Where will PostgreSQL backups be stored?
6. Which authentication method will be used?
7. Will the product be free, subscription-based, or freemium?
8. What are the monthly AI and infrastructure budgets?

Do not let unresolved provider choices leak into business logic. Use configuration and adapters.

---

# 15. Master prompt for an AI coding agent

Use the following prompt with your coding agent (for example, an IDE coding assistant). Ask it to work phase by phase rather than generating the entire system in one pass.

---

## MASTER PROMPT

You are a senior software architect and full-stack engineer. Help me build a production-minded AI-powered English News Learning Platform in this GitHub repository.

### Product goal

Build a responsive website that collects news from permitted internet sources and turns it into English-learning material for CEFR levels A1, A2, B1, B2, C1, and C2.

The platform should eventually support a mobile app, but the first release is a web MVP.

### Required technology stack

- Frontend: Next.js, TypeScript, Tailwind CSS.
- Backend: Python, FastAPI, Pydantic.
- Database: PostgreSQL.
- ORM and migrations: SQLAlchemy and Alembic.
- Background processing: Celery.
- Queue and cache: Redis.
- News ingestion: RSS feeds and licensed news APIs.
- AI: use a provider abstraction so the provider can be changed through configuration.
- Testing: Pytest, frontend unit tests, and Playwright for critical end-to-end flows.
- Containers: Docker and Docker Compose.
- CI/CD: GitHub Actions.
- Container registry: GitHub Container Registry (GHCR).
- Deployment: provider-independent Docker deployment, initially targeting a Linux VPS or another Docker-compatible host.
- Monitoring: structured logs, health checks, error tracking, and metrics.

Do not use Azure-specific services or make Azure a project dependency.

### Architecture requirements

1. Use a monorepo with separate `frontend` and `backend` directories.
2. Start with a modular monolith, not microservices.
3. Run the API, worker, and scheduler as separate processes/containers.
4. Keep external news and AI integrations behind adapters/interfaces.
5. Use PostgreSQL as the source of truth.
6. Use Redis for task queueing and caching.
7. Make all long-running crawling and AI operations asynchronous.
8. Version API routes under `/api/v1`.
9. Use Alembic for every database schema change.
10. Keep configuration in environment variables and provide `.env.example`.

### Product features

Implement in stages:

1. User registration, login, and profile.
2. News source management.
3. RSS/API news ingestion.
4. Article metadata normalization and duplicate detection.
5. CEFR difficulty estimation.
6. On-demand article adaptation for a selected CEFR level.
7. Vocabulary extraction with definitions and examples.
8. Reading-comprehension quiz generation.
9. Vocabulary bookmarking.
10. Quiz results and learning progress.
11. Admin visibility into crawl jobs and AI processing failures.

### Copyright and crawler safety

- Do not assume publicly accessible articles can be republished.
- Respect publisher terms, API licenses, robots rules, and applicable law.
- Prefer metadata, attribution, canonical URLs, licensed content, and independently generated learning material.
- Do not bypass paywalls, authentication, rate limits, or technical restrictions.
- Restrict crawling to explicitly configured and approved sources.
- Defend URL fetching against SSRF, private IP targets, unsafe redirects, and unexpected content types.
- Keep the original source attribution and link visible.

### AI requirements

1. Use typed Pydantic schemas for AI output.
2. Keep prompts in version-controlled files.
3. Record model, prompt version, generation status, and timestamps.
4. Validate AI responses before saving them.
5. Add bounded retries for transient failures.
6. Cache generated output using article ID, target CEFR level, model, and prompt version.
7. Generate requested levels on demand to control cost.
8. Track token usage and estimated cost.
9. Treat CEFR classification as an estimate, not an official certification.
10. Add a manually reviewed evaluation dataset and quality checks.

### Docker requirements

- Create production-appropriate Dockerfiles.
- Use multi-stage builds where practical.
- Run application containers as non-root users.
- Pin base images and dependencies.
- Add `.dockerignore`.
- Add container health checks.
- Use persistent local database volumes.
- Do not put secrets in images.
- Provide Docker Compose for local development.
- Document build, start, logs, test, migration, and shutdown commands.

### GitHub CI/CD requirements

Create GitHub Actions workflows that:

- Run backend linting, formatting checks, tests, and type checks.
- Run frontend linting, TypeScript checks, tests, and production build.
- Run integration tests using PostgreSQL and Redis services.
- Build Docker images.
- Scan dependencies and images for vulnerabilities.
- Publish immutable, commit-SHA-tagged images to GHCR after the appropriate branch or release event.
- Support staging deployment and a production approval gate.
- Use least-privilege workflow permissions.
- Use GitHub Environments for deployment secrets.
- Never commit credentials.
- Do not assume GitHub hosts the backend runtime or database.

The actual deployment host must be configurable and confirmed before implementing provider-specific deployment commands.

### Code quality requirements

- Follow clear Python and TypeScript conventions.
- Use type hints.
- Keep functions and modules focused.
- Separate API routes, business logic, repositories, models, and integrations.
- Add tests for important business logic.
- Use structured logging.
- Add consistent error handling.
- Avoid unnecessary abstractions and premature microservices.
- Document non-obvious decisions.
- Do not silently swallow exceptions.
- Do not use placeholder implementations while claiming a feature is complete.

### How you must work

Work incrementally. Do not generate the entire application in one response or make large, unrelated changes.

For each phase:

1. Inspect the existing repository before changing anything.
2. Summarize the current state and identify missing pieces.
3. Propose a small implementation plan.
4. List the files you intend to create or modify.
5. Implement only the agreed phase.
6. Run relevant tests, linting, type checks, and Docker validation.
7. Fix failures caused by your changes.
8. Summarize changes and commands/results.
9. Identify remaining risks and the next recommended phase.

Do not overwrite existing work without inspecting it. Do not invent successful test results. Ask for clarification when a decision materially affects architecture, security, cost, or deployment.

### First task

Start with **Phase 0 and Phase 1 only**:

- Inspect the repository.
- Propose the initial architecture and directory structure.
- Identify decisions that must be made before implementation.
- Create the initial project skeleton.
- Add Dockerfiles and Docker Compose for the local development environment.
- Add `.env.example`, `.gitignore`, `.dockerignore`, and README setup instructions.
- Add basic frontend and backend health endpoints/pages.
- Verify the environment can build and start.
- Do not implement news crawling, AI processing, authentication, or production deployment yet.

At the end, report:
- Architecture decisions.
- Files created or changed.
- Commands executed.
- Actual test/build results.
- Known limitations.
- The next phase to implement.

---

# 16. Recommended first actions

Do these in order:

1. Create a private GitHub repository named `english-news-platform`.
2. Add this plan as `docs/project-plan.md`.
3. Open the repository in your coding IDE.
4. Give the coding agent the Master Prompt above.
5. Let it inspect the repository and implement only Phase 0 and Phase 1.
6. Review the Docker setup and make sure it works on your local machine before moving to CI/CD.

**Do not start by asking an AI agent to build everything.** A phased implementation with tests and review will produce a much more maintainable result.
