# Autonomous AI Product & Engineering Agent

An AI-native platform that turns natural-language business and operations requests into investigated, classified, planned, tracked, and verifiable outcomes.

## Current milestone

**Milestone 5 — Product management and ownership**

The backend currently supports:
- Conversational requirement gathering and five-category issue classification.
- SQL persistence, source-aware organisational knowledge retrieval, and historical issue matching.
- Bounded bug investigation with a proposed patch tested in an isolated workspace.
- Versioned product requirements documents (PRDs) and linked engineering tickets.
- Explicit stakeholder approval, rejection, or change requests.
- Manual recording and resolution of contradictory requirements.
- Ticket ownership, priority and status updates.
- Blockers with owners, due dates, resolution notes, and linked ticket status.
- Follow-up assignments and completion.
- Issue closure checks that block closure until the latest PRD is approved, its tickets are done, conflicts are resolved, blockers are closed, and follow-ups are complete.

See [requirement gathering](docs/REQUIREMENT_GATHERING.md), [classification](docs/CLASSIFICATION.md), [persistence and knowledge](docs/PERSISTENCE_AND_KNOWLEDGE.md), [bug investigation](docs/BUG_INVESTIGATION.md), [product management](docs/PRODUCT_MANAGEMENT.md), and the [implementation plan](docs/IMPLEMENTATION_PLAN.md).

## Technology

- Python 3.12 recommended
- FastAPI
- LangGraph
- LangChain structured model and embedding integrations
- SQLAlchemy 2
- PostgreSQL (recommended) / SQLite (quick local fallback)
- Pytest

## Local setup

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

These Docker Compose credentials are for local development only.

### SQLite fallback

```env
APP_DATABASE_URL=sqlite:///./data/agent.db
```

Start the API:

```bash
uvicorn backend.app.main:app --reload
```

API documentation: `http://127.0.0.1:8000/docs`.

## Model and embedding configuration

The default `APP_LLM_PROVIDER=mock` and `APP_EMBEDDING_PROVIDER=mock` work without API keys. Mock embeddings are deterministic hashed-token vectors and are only a local lexical baseline.

For Gemini or OpenAI, install the corresponding optional requirements file, configure `APP_LLM_PROVIDER`, `APP_LLM_MODEL`, `APP_EMBEDDING_PROVIDER`, `APP_EMBEDDING_MODEL`, and the relevant API key in `.env`. Never commit API keys.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/issues` | Create an issue and start requirement gathering |
| GET | `/api/v1/issues/{issue_id}` | Read persisted issue and conversation |
| POST | `/api/v1/issues/{issue_id}/messages` | Add context and continue the conversation |
| POST | `/api/v1/knowledge/documents` | Ingest source-aware knowledge |
| GET | `/api/v1/knowledge/search?q=...` | Search active knowledge |
| POST | `/api/v1/product/issues/{issue_id}/plans` | Generate a versioned PRD and engineering tickets |
| GET | `/api/v1/product/issues/{issue_id}/plans` | List PRD versions |
| POST | `/api/v1/product/plans/{prd_id}/decisions` | Record stakeholder approval / rejection / change request |
| POST | `/api/v1/product/plans/{prd_id}/conflicts` | Record a requirement conflict |
| POST | `/api/v1/product/conflicts/{conflict_id}/resolve` | Record an explicit conflict resolution |
| PATCH | `/api/v1/product/tickets/{ticket_id}` | Update ticket owner, status, or priority |
| POST | `/api/v1/product/issues/{issue_id}/blockers` | Create a blocker |
| PATCH | `/api/v1/product/blockers/{blocker_id}` | Resolve, cancel, or reassign a blocker |
| POST | `/api/v1/product/issues/{issue_id}/follow-ups` | Create an owned follow-up |
| POST | `/api/v1/product/follow-ups/{follow_up_id}/complete` | Complete a follow-up |
| GET | `/api/v1/product/issues/{issue_id}/management` | Read plans, tickets, blockers, follow-ups and closure readiness |
| POST | `/api/v1/product/issues/{issue_id}/close` | Close only when delivery checks pass |

See `/docs` for request schemas and interactive API exploration.

## Tests

```bash
python -m pytest -v
```

GitHub Actions runs the suite against PostgreSQL 16. Local tests use the configured `APP_DATABASE_URL`.

## Current limitations

- Mock requirement, classification, bug-fix, and product-planning agents are deterministic demonstrations. Configure a real LLM provider for model-generated reasoning.
- Product ownership names are supplied explicitly; the system does not infer real staff or create assignments in external project trackers.
- PRD generation creates drafts. Approval requires an explicit stakeholder decision recorded through the API. Authentication and role-based authorisation are not yet implemented.
- Conflicts discovered by retrieval or entered by users require a human resolution. The prototype's retrieval conflict signal is limited and should not be treated as a complete policy contradiction detector.
- Bug investigation is restricted to one seeded collection-summary defect and one allowlisted file. Its workspace is filesystem/process-level isolation, not a hardened container boundary.
- Mock embeddings use feature hashing, not semantic embeddings. Similarity ranking currently loads active vectors into Python; use pgvector before scaling.
- SQLAlchemy `create_all` is used for the prototype; managed Alembic migrations are still required.
- The knowledge ingestion API is unauthenticated and must not be exposed publicly.

## Engineering principles

1. Every issue has database-backed state, messages, and audit events.
2. Agents share structured state and cite concrete evidence.
3. External actions are bounded by explicit permissions.
4. PRDs, tickets, and code fixes remain proposals until validated or approved by a person.
5. Conflicts, decisions, blockers, follow-ups, and closure checks are auditable.
