.PHONY: help up down logs ps test backend-test backend-lint frontend-test frontend-lint frontend-build migrate

help:
	@echo "Available commands:"
	@echo "  make up             Start full Docker Compose development stack"
	@echo "  make down           Stop Docker Compose services"
	@echo "  make logs           Follow API and worker logs"
	@echo "  make ps             Show running Docker Compose containers"
	@echo "  make migrate        Run Alembic migrations inside api container"
	@echo "  make test           Run backend + frontend tests locally"
	@echo "  make backend-lint   Run Ruff & MyPy locally"
	@echo "  make backend-test   Run Pytest locally"
	@echo "  make frontend-lint  Run ESLint & TypeScript check locally"
	@echo "  make frontend-test  Run Vitest unit tests locally"
	@echo "  make frontend-build Build Next.js production bundle locally"

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f api worker beat

ps:
	docker compose ps

migrate:
	docker compose exec api alembic upgrade head

backend-lint:
	cd backend && .venv/bin/ruff check app tests alembic && .venv/bin/ruff format --check app tests && .venv/bin/mypy app

backend-test:
	cd backend && .venv/bin/pytest

frontend-lint:
	cd frontend && npm run lint && npm run typecheck

frontend-test:
	cd frontend && npm test

frontend-build:
	cd frontend && npm run build

test: backend-lint backend-test frontend-lint frontend-test
