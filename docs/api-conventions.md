# API Conventions

All REST endpoints are versioned under `/api/v1` and documented via FastAPI OpenAPI (`/docs`).

## Endpoint Groups

- `/api/v1/health` — Liveness & readiness checks (database/broker status)
- `/api/v1/auth` — Registration, login, token refresh, current user
- `/api/v1/users` — Profile & CEFR preference management
- `/api/v1/news` — News feed listing & filtering (CEFR level, source, search, pagination)
- `/api/v1/articles` — Article details, cached CEFR versions, on-demand generation trigger
- `/api/v1/vocabulary` — Saved/article vocabulary listing & bookmarking status updates
- `/api/v1/quizzes` — Quiz retrieval & answer submission
- `/api/v1/progress` — User reading/quiz statistics & history
- `/api/v1/admin/sources` — Admin news source configuration & manual crawl trigger
- `/api/v1/admin/crawl-jobs` — Admin visibility into crawl jobs & AI generation failures/costs

## Conventions

- **Correlation IDs:** Every response includes `X-Request-ID` (propagated or generated).
- **Pagination:** List endpoints support `page` (1-indexed) and `page_size` with `total`, `items`, `page`, `page_size` metadata.
- **Errors:** Consistent JSON shape `{"detail": ..., "code": ..., "request_id": ...}`.
- **Auth:** Bearer JWT access tokens; Argon2id password hashing; role checks (`learner` vs `admin`).
- **Rate limiting:** Applied to authentication and AI-generation endpoints.
