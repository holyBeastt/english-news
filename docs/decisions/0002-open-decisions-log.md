# ADR-0002: Pre-Production Decisions Log

- **Status:** Open (Tracking Section 14 items)
- **Date:** 2026-11-30

These business, legal, and provider choices must be confirmed before public launch. Code keeps them isolated behind configuration and adapters so development is not blocked:

1. **Permitted publishers & APIs:** Confirm specific RSS feeds / licensed news API terms and populate `news_sources` accordingly.
2. **Content storage policy:** Default implementation stores article metadata, canonical URL, publisher attribution, permitted excerpts, and independently generated AI learning content (no unauthorized full-text republication).
3. **Production AI provider & model:** `AI_PROVIDER` supports `mock` (dev/CI) and `openai_compatible` (OpenAI / OpenRouter / self-hosted vLLM). Choose production vendor and rate limits before launch.
4. **Production host:** Provider-independent Docker Compose + Caddy setup (`docker-compose.prod.yml`) targets a Linux VPS or compatible Docker host; confirm concrete host and DNS before enabling automated CD.
5. **Backup destination:** `infrastructure/deploy/backup-postgres.sh` writes local compressed dumps; configure off-host encrypted backup sync (S3-compatible object storage / remote target) before launch.
6. **Authentication method:** Initial MVP uses email + Argon2id password + JWT access/refresh tokens; evaluate adding OAuth/magic links later.
7. **Monetization model:** Confirm free / freemium / subscription tier limits before enforcing plan-based AI quotas.
8. **Monthly AI & infra budget:** Configured via `AI_DAILY_BUDGET_USD` and tracked per `article_version` (`token_usage`, `estimated_cost_usd`).
