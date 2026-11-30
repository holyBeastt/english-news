# Deployment & Operations

## Strategy

Images are built by GitHub Actions, scanned for vulnerabilities, and pushed to **GitHub Container Registry (GHCR)** with immutable commit-SHA tags (`ghcr.io/<owner>/english-news-api:<git-sha>` and `ghcr.io/<owner>/english-news-frontend:<git-sha>`).

Production runs via `docker-compose.prod.yml` on a Linux VPS (or any Docker-compatible host) behind a Caddy HTTPS reverse proxy (`infrastructure/deploy/Caddyfile`). PostgreSQL and Redis are bound only to the internal Docker network and never exposed publicly.

## Pre-Deployment Checklist

1. Configure production secrets in GitHub Environments (`staging` and `production`) and on the host `.env` (do not commit secrets).
2. Confirm `SECRET_KEY`, `POSTGRES_PASSWORD`, `AI_API_KEY`, `CORS_ORIGINS`, and `DOMAIN_NAME`.
3. Run database backup before applying migrations:
   ```bash
   ./infrastructure/deploy/backup-postgres.sh
   ```
4. Deploy pinned image tag:
   ```bash
   IMAGE_TAG=<git-sha> ./infrastructure/deploy/deploy-vps.sh
   ```
5. Verify `/api/v1/health/ready` and frontend `/` return HTTP 200.

## Backup & Restore Verification

- Backup script: `infrastructure/deploy/backup-postgres.sh` (compressed `pg_dump` with retention rotation).
- Restore script: `infrastructure/deploy/restore-postgres.sh` (documented restore procedure — test on staging before production launch).
