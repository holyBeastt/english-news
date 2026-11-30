# Development Setup

## Prerequisites

- **Recommended (Docker workflow):** Docker Engine & Docker Compose v2
- **Local runtime workflow (without Docker):** Python 3.11.11, Node.js 24.19.0, npm 11+

## Option 1: Docker Compose (Recommended)

```bash
cp .env.example .env
docker compose up --build -d
docker compose exec api alembic upgrade head
docker compose ps
```

Useful commands:

```bash
docker compose logs -f api worker beat
docker compose exec api pytest
docker compose down
docker compose down -v   # Destructive: removes local postgres volume
```

## Option 2: Local Virtual Environment & Node (No Docker)

### Backend

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Run backend checks:

```bash
cd backend
.venv/bin/ruff check app tests alembic
.venv/bin/ruff format --check app tests
.venv/bin/mypy app
.venv/bin/pytest
```

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Run frontend checks:

```bash
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
```
