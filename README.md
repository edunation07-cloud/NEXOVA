# NEXOVA — Intelligence That Evolves

NEXOVA is an AI-powered marketing intelligence platform. This repository contains the Step 1 project foundation: an independently runnable Next.js frontend and FastAPI backend, a dark design system, route placeholders, PostgreSQL configuration, migration scaffolding, and health checks. Product behavior and external integrations are intentionally not simulated.

## Requirements

- Node.js 20.9 or newer and npm
- Python 3.11 or newer
- PostgreSQL 15 or newer for database-backed development

The frontend can run without PostgreSQL or the backend. The backend health endpoint can run without PostgreSQL; database operations and migrations require a reachable database.

## Configure

Copy `.env.example` to `.env` and adjust values for your local setup. Keep `.env` private; it is ignored by Git. The frontend reads only `NEXT_PUBLIC_API_BASE_URL`. Backend settings read database credentials and other configuration server-side. Never put secrets in `NEXT_PUBLIC_*` variables.

From the repository root, PowerShell: `Copy-Item .env.example .env`. macOS/Linux: `cp .env.example .env`.

For Content Studio, set `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`, `HINDSIGHT_BANK_ID`, `GROQ_API_KEY`, and `GROQ_MODEL` in the root `.env`. Use the API URL and bank ID from your Hindsight account and a model enabled for your Groq account. Keep API keys private. Configuration status only reports whether values are present; it does not claim service connectivity or successful memory retention. See [docs/content-studio.md](docs/content-studio.md).

## Run the frontend

```bash
cd frontend
npm install
npm run dev
```

After dependencies are installed, use `npm run build` for a production build and `npx tsc --noEmit` for a standalone TypeScript check.

Open http://localhost:3000. The ten module routes are available from the shared navigation.

## Run the backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

Backend health: http://localhost:8000/health. API health: http://localhost:8000/api/v1/health. Interactive API docs: http://localhost:8000/docs.

## Database migrations

Set `DATABASE_URL` in `.env`, ensure PostgreSQL is running, then from `backend/` with the virtual environment active:

```bash
alembic upgrade head
```

The initial migration establishes Alembic’s version tracking and is the baseline for future schema migrations. Create later revisions with `alembic revision --autogenerate -m "describe change"` and review generated SQL before applying it.

## Checks

Frontend: `cd frontend && npm test` (Vitest), `npm run lint`, `npm run build`, and `npx tsc --noEmit`.

Backend: `cd backend && python -m pytest`.

The backend dependencies include the official `hindsight-client` and `groq` SDKs. Python 3.13 is the conservative environment choice for these SDKs. Do not delete an existing virtual environment to change Python versions; create a separate environment if needed. From the repository root in PowerShell: `py -3.13 -m venv backend\.venv-py313`, then activate it and run `python -m pip install -e "backend[dev]"`.

## Architecture

See [docs/architecture.md](docs/architecture.md) and [docs/design-system.md](docs/design-system.md). Agent contracts live in `backend/app/agents/`; the shared provider-neutral memory contract lives in `backend/app/memory/`. Hindsight, Groq, and social-platform integrations are not connected in this foundation.
