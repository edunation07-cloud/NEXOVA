NEXOVA — Intelligence That Evolves

NEXOVA is an AI-powered marketing intelligence platform designed to create more context-aware and consistent marketing content through persistent brand memory.

Its Content Studio combines Groq-powered content generation with Hindsight-powered memory, allowing brand information, preferences, and feedback to inform future generations.

Key Features

- AI Content Generation: Generate marketing content using Groq.
- Persistent Brand Memory: Store and recall brand profiles and relevant context using Hindsight.
- Feedback-Based Refinement: Retain user feedback and corrections to guide future generations.
- Context-Aware Generation: Use relevant brand information and remembered restrictions when generating content.
- Modern Interface: A dark-themed Next.js frontend with a shared design system.

Technology Stack

- Frontend: Next.js, React, TypeScript
- Backend: Python, FastAPI
- AI Generation: Groq
- Memory: Hindsight
- Database Configuration: PostgreSQL
- API Documentation: FastAPI / OpenAPI

Requirements

- Node.js 20.9 or newer and npm
- Python 3.11 or newer
- PostgreSQL 15 or newer for database-backed development

The frontend can run independently. The backend health endpoints can run without PostgreSQL. Database operations and migrations require a reachable database.

Configuration

Copy ".env.example" to ".env" and configure the required values.

PowerShell:

Copy-Item .env.example .env

macOS/Linux:

cp .env.example .env

For Content Studio, configure these variables in the root ".env":

- "HINDSIGHT_BASE_URL"
- "HINDSIGHT_API_KEY"
- "HINDSIGHT_BANK_ID"
- "GROQ_API_KEY"
- "GROQ_MODEL"

Use the API URL and bank ID from your Hindsight account and a model enabled for your Groq account.

Keep API keys private. Never put secrets in "NEXT_PUBLIC_*" variables.

Configuration status indicates whether required values are present; it does not independently establish provider connectivity or successful memory retention.

See "docs/content-studio.md" (docs/content-studio.md) for additional details.

Run the Frontend

cd frontend
npm install
npm run dev

Open:

http://localhost:3000

For a production build:

npm run build

Run the Backend

cd backend
python -m venv .venv

Activate the environment:

Windows PowerShell:

.\.venv\Scripts\Activate.ps1

macOS/Linux:

source .venv/bin/activate

Install dependencies and start the server:

python -m pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000

Backend health:

http://localhost:8000/health

API health:

http://localhost:8000/api/v1/health

Interactive API documentation:

http://localhost:8000/docs

Database Migrations

Set "DATABASE_URL" in ".env", ensure PostgreSQL is running, and execute from the backend directory:

alembic upgrade head

The initial migration establishes Alembic's version tracking and serves as the baseline for future schema migrations.

Testing and Quality Checks

Frontend:

cd frontend
npm test
npm run lint
npm run build
npx tsc --noEmit

Backend:

cd backend
python -m pytest

Python 3.13 is the conservative environment choice for the Hindsight and Groq SDKs.

Architecture and Documentation
![NEXOVA Architecture](docs/architecture.png)
- "Architecture" (docs/architecture.md)
- "Design System" (docs/design-system.md)
- "Content Studio" (docs/content-studio.md)

The backend keeps agent logic and memory contracts organized separately to support maintainability and future integrations.

Project Vision

NEXOVA aims to make AI-generated marketing more consistent and context-aware by giving AI systems access to relevant brand knowledge and user feedback over time.

NEXOVA — Intelligence That Evolves.