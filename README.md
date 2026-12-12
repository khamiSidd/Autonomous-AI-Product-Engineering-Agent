# Autonomous AI Product & Engineering Agent

An AI-native platform that turns natural-language business and operations requests into investigated, classified, tracked, and verifiable outcomes.

## Current milestone

**Milestone 3 — Persistence and organisational knowledge**

The backend currently supports:
- Creating an issue from natural language and gathering requirements conversationally.
- Classifying sufficiently clarified issues into the five assignment categories.
- Persisting issue snapshots, messages, and decision events in SQL.
- Resuming an issue conversation from its database snapshot after an application restart.
- Ingesting product documents, PRDs, business rules, and historical issue knowledge with source metadata.
- Retrieving relevant knowledge and supplying it to LLM prompts.
- Tracking source freshness, superseded versions, and possible conflicts.

See [requirement gathering](docs/REQUIREMENT_GATHERING.md), [classification](docs/CLASSIFICATION.md), [persistence and knowledge](docs/PERSISTENCE_AND_KNOWLEDGE.md), and the [implementation plan](docs/IMPLEMENTATION_PLAN.md).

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
source .venv/bin/activate       # macOS / Linux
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

To use Gemini, install:

```bash
pip install -r requirements-gemini.txt
```

Set `APP_LLM_PROVIDER=google_genai`, `APP_LLM_MODEL` to a chat model available to your account, `APP_EMBEDDING_PROVIDER=google_genai`, `APP_EMBEDDING_MODEL=gemini-embedding-2-preview`, and `GOOGLE_API_KEY` in `.env`.

To use OpenAI, install:

```bash
pip install -r requirements-openai.txt
```

Set `APP_LLM_PROVIDER=openai`, `APP_LLM_MODEL` to a chat model available to your account, `APP_EMBEDDING_PROVIDER=openai`, `APP_EMBEDDING_MODEL=text-embedding-3-small`, and `OPENAI_API_KEY` in `.env`.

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

GitHub Actions runs the suite against PostgreSQL 16. Local tests use the database configured by `APP_DATABASE_URL`.

## Current limitations

- The default mock analyzer/classifier are deterministic and limited. Configure a real LLM provider for contextual reasoning.
- Mock embeddings use feature hashing, not a semantic embedding model.
- Similarity ranking currently loads active vectors into Python. Use pgvector or a dedicated vector database before scaling.
- SQLAlchemy `create_all` is used for this prototype; add Alembic migrations before production.
- Human-review flags are recorded, but approval UI and permissions are not implemented.
- The knowledge ingestion endpoint is unauthenticated and must not be exposed publicly.
- Authentication/RBAC, bug investigation, and product PRD generation remain future milestones.

## Engineering principles

1. Each issue has an explicit database-backed workflow state and conversation history.
2. Agents share structured state rather than disconnected chat histories.
3. External actions are bounded by explicit permissions.
4. Code changes are tested in a sandbox; production changes require human approval.
5. Decisions, evidence, source metadata, and state transitions are auditable.
6. AI outputs remain proposals until validated.
