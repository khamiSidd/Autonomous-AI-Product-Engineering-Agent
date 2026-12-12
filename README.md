# Autonomous AI Product & Engineering Agent

An AI-native platform that turns natural-language business and operations requests into investigated, classified, tracked, and verifiable outcomes.

## Current milestone

**Milestone 4 — Bug investigation sandbox**

The backend currently supports:
- Creating an issue from natural language and gathering requirements conversationally.
- Classifying sufficiently clarified issues into the five assignment categories.
- Persisting issue snapshots, messages, and decision events in SQL.
- Retrieving source-aware organisational knowledge.
- Investigating bug-classified issues in a deterministic collection-management sandbox.
- Inspecting a sandbox API, read-only SQLite records, recent logs, and allowlisted source files.
- Proposing a constrained correction in an isolated working copy and running sandbox acceptance tests.
- Recording the evidence, proposed patch, test output, and required human review in the issue state.

See [requirement gathering](docs/REQUIREMENT_GATHERING.md), [classification](docs/CLASSIFICATION.md), [persistence and knowledge](docs/PERSISTENCE_AND_KNOWLEDGE.md), [bug investigation](docs/BUG_INVESTIGATION.md), and the [implementation plan](docs/IMPLEMENTATION_PLAN.md).

## Technology

- Python 3.11+
- FastAPI
- LangGraph
- LangChain structured model and embedding integrations
- SQLAlchemy 2
- PostgreSQL (recommended) / SQLite (quick local fallback)
- Pytest

## Local setup

Python 3.12 is recommended.

```bash
git clone https://github.com/khamiSidd/Autonomous-AI-Product-Engineering-Agent.git
cd Autonomous-AI-Product-Engineering-Agent
git switch setup

python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
```

### PostgreSQL (recommended)

```bash
docker compose up -d db
```

Set this in `.env`:

```env
APP_DATABASE_URL=postgresql+psycopg://agent:agent@localhost:5432/agentdb
```

The Docker Compose credentials are for local development only. Change them before using a shared environment.

### SQLite fallback

For a quick local smoke test, keep:

```env
APP_DATABASE_URL=sqlite:///./data/agent.db
```

Start the API:

```bash
uvicorn backend.app.main:app --reload
```

API documentation: `http://127.0.0.1:8000/docs`.

## Model and embedding configuration

The default `APP_LLM_PROVIDER=mock` and `APP_EMBEDDING_PROVIDER=mock` modes work without API keys. Mock embeddings are deterministic hashed-token vectors and are only a local lexical baseline.

To use Gemini, install `requirements-gemini.txt`, set `APP_LLM_PROVIDER=google_genai`, `APP_LLM_MODEL` to a supported chat model, `APP_EMBEDDING_PROVIDER=google_genai`, `APP_EMBEDDING_MODEL=gemini-embedding-2-preview`, and `GOOGLE_API_KEY` in `.env`.

To use OpenAI, install `requirements-openai.txt`, set `APP_LLM_PROVIDER=openai`, `APP_LLM_MODEL` to a supported chat model, `APP_EMBEDDING_PROVIDER=openai`, `APP_EMBEDDING_MODEL=text-embedding-3-small`, and `OPENAI_API_KEY` in `.env`.

Never commit real API keys or secrets.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/issues` | Create an issue and start requirement gathering |
| GET | `/api/v1/issues/{issue_id}` | Read persisted issue and conversation |
| POST | `/api/v1/issues/{issue_id}/messages` | Add context and continue the conversation |
| POST | `/api/v1/knowledge/documents` | Ingest a source-aware knowledge document |
| GET | `/api/v1/knowledge/search?q=...` | Retrieve relevant active knowledge |

## Tests

```bash
python -m pytest -v
```

GitHub Actions runs the suite against PostgreSQL 16. Local tests use the database configured by `APP_DATABASE_URL`. The seeded bug acceptance tests are run separately in an isolated workspace by the investigation tools.

## Current limitations

- The mock analyzer/classifier and mock bug fixer are deterministic demonstrations; configure a real LLM provider for contextual reasoning.
- The bug investigation tool is deliberately restricted to one seeded collection-summary defect and one allowlisted file.
- The patch is tested in a copied workspace but is not merged, deployed, or applied to the checked-out source.
- This is a filesystem/process-level sandbox, not a hardened OS container. Do not run untrusted patches or expose it as a public service.
- Mock embeddings use feature hashing, not semantic embeddings.
- Similarity ranking loads active vectors into Python; use pgvector or a dedicated vector database before scaling.
- SQLAlchemy `create_all` is used for this prototype; add Alembic migrations before production.
- Approval UI, authentication/RBAC, and audit permissions remain future work.

## Engineering principles

1. Each issue has an explicit database-backed workflow state and conversation history.
2. Agents share structured state rather than disconnected chat histories.
3. External actions are bounded by explicit permissions.
4. Proposed code changes are tested in an isolated sandbox; integration requires human approval.
5. Decisions, evidence, source metadata, and state transitions are auditable.
6. AI outputs remain proposals until validated.
