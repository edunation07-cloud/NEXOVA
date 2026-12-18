# Content Studio preparation

## Workflow boundaries

The current focused flow has API operations to retain brand identity in a configured Hindsight bank, recall that context for a new brief, generate a draft using Groq, return the recalled evidence, and retain approval or feedback. Integration status reports configuration presence only. It does not health-check either provider. A successful API operation is required before the UI reports that data was retained.

The adapter in `backend/app/memory/hindsight.py` implements the shared `MemoryService` contract using the documented `Hindsight` Python client's synchronous `retain` and `recall` methods. Calls run in a worker thread so the async FastAPI event loop is not blocked. The configured bank is dedicated to NEXOVA demo data; namespace is supplied as retain context and included in recall queries. Keep this as a single-workspace demo until tenant isolation is designed and verified.

`backend/app/agents/marketing_content.py` recalls before generation and places the returned memory text in the Groq prompt. It does not generate if recall returns no usable evidence. The Content Studio presents the memory evidence returned by Hindsight. Feedback is retained through the same memory interface. PostgreSQL is not needed for this workflow: the demo's brand and feedback memory is stored through Hindsight. No local schema or migration is required for it.

## Configure credentials

Keep the existing root `.env` file in place. Open it in a local editor and add or edit these entries without pasting credentials into chat:

```dotenv
HINDSIGHT_BASE_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=your-private-hindsight-key
HINDSIGHT_BANK_ID=your-nexova-demo-bank-id
GROQ_API_KEY=your-private-groq-key
GROQ_MODEL=your-enabled-groq-model
```

Use the endpoint and bank ID shown by your Hindsight deployment/account, and select a model currently enabled for the Groq account. Do not put these values in `NEXT_PUBLIC_*`, source files, screenshots, or logs. Restart the backend after editing `.env`. The UI will only show whether settings are present; test a successful brand retain, a separate content generation that displays actual recalled evidence, and feedback retention to verify the live loop.

Install the backend project and its development dependencies from the repository root after activating the intended Python environment:

```powershell
python -m pip install -e "backend[dev]"
```

The project declares `hindsight-client` and `groq` as backend dependencies. Tests can inject mocked SDK clients; these tests verify application behavior only and do not verify network access, credentials, bank existence, billing, or persistent Hindsight storage.

## Python environment

PyPI currently declares Python `>=3.10` for both `hindsight-client` and `groq`; the existing project uses FastAPI and Pydantic 2. Their published metadata does not state a conflict with those packages. Python 3.13 is the conservative choice because Groq publishes an explicit Python 3.13 classifier, while the current 3.15 virtual environment is newer than the SDK's declared and classified support. Preserve `backend/.venv`; if needed, create another environment rather than replacing it:

```powershell
py -3.13 -m venv backend\.venv-py313
backend\.venv-py313\Scripts\Activate.ps1
python -m pip install -e "backend[dev]"
```

## Database

This preparation does not change PostgreSQL models, schema, or migration files. Do not run Alembic for the memory workflow. Hindsight is the persistence system for this demo's brand and feedback context.
