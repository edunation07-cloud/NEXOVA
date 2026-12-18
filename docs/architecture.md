# NEXOVA architecture

## Runtime boundaries

`frontend/` is an independently runnable Next.js application. `backend/` is an independently runnable FastAPI application. The browser uses `NEXT_PUBLIC_API_BASE_URL`; server credentials and database settings are read only by the backend. The frontend can start without the API, and backend liveness checks do not require PostgreSQL.

## Backend layers

- `api/` owns HTTP routing and request/response boundaries.
- `services/` is reserved for application business logic.
- `agents/` contains the specialised `Agent` contract, `AgentOrchestrator`, and the focused `MarketingContentAgent` workflow.
- `memory/` defines the provider-neutral `MemoryService` protocol and a Hindsight SDK adapter. The agent depends on the protocol, not the vendor SDK.
- `core/` owns settings and logging. `db/` owns SQLAlchemy base and session setup. Alembic migrations live in `migrations/`.

Hindsight and Groq integrations are prepared in the backend. They require configured credentials and successful provider calls; no local/fake memory or generated output is used. The Content Studio indicates configuration presence separately from verified connectivity. There are no social integrations or seeded performance metrics.

## Focused Content Studio

The API retains brand details, recalls relevant memories before asking Groq for a draft, returns the actual recall evidence, and retains approval or feedback. See `docs/content-studio.md` for configuration and verification boundaries. This workflow uses Hindsight as its persistence layer and does not require PostgreSQL records or a migration.

## Persistence and configuration

PostgreSQL uses SQLAlchemy 2 and Psycopg 3. Alembic migrations read the same `DATABASE_URL` as the application. The initial migration is a baseline; domain tables should be added in reviewed revisions. Copy `.env.example` to `.env`; do not commit credentials. Only the API base URL is exposed to browser code.

## Frontend structure

The app router has one route per product module and a shared `AppShell` navigation. `ModulePlaceholder` makes incomplete behavior explicit. Reusable presentation components live in `src/components`; module work can grow under `src/features`. The token palette and base treatments are centralized in Tailwind configuration and `globals.css`.

## Checks

Frontend tests use Vitest, jsdom, and Testing Library. Backend tests use pytest and FastAPI TestClient. Keep tests local to their app so the two applications remain independently installable and verifiable.
