#!/usr/bin/env bash
set -euo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"

: "${GHCR_OWNER:?GHCR_OWNER must be set}"
: "${IMAGE_TAG:?IMAGE_TAG must be set to an immutable git SHA or release tag}"

if [ "$IMAGE_TAG" = "latest" ]; then
  echo "Refusing to deploy mutable 'latest' tag in production." >&2
  exit 1
fi

if docker compose -f "$COMPOSE_FILE" ps --status running --services | grep -qx "postgres"; then
  ./infrastructure/deploy/backup-postgres.sh
fi

docker compose -f "$COMPOSE_FILE" pull
docker compose -f "$COMPOSE_FILE" up -d
docker compose -f "$COMPOSE_FILE" exec -T api alembic upgrade head
docker compose -f "$COMPOSE_FILE" exec -T api curl -fsS http://127.0.0.1:8000/api/v1/health/ready

echo "Deployment succeeded for tag $IMAGE_TAG"
