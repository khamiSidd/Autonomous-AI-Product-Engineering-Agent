# Autonomous AI Product & Engineering Agent

An AI-native platform that turns natural-language business and operations requests into investigated, classified, planned, tracked, and verifiable outcomes.

## Current milestone

**Milestone 8 — Workspace authentication and role-based access control**

The backend currently supports:
- Conversational requirement gathering and five-category issue classification.
- SQL persistence, source-aware organisational knowledge retrieval, and historical issue matching.
- Bounded bug investigation with a proposed patch tested in an isolated workspace.
- Versioned product requirements documents (PRDs) and linked engineering tickets.
- Explicit stakeholder approval, rejection, and change requests.
- Conflict records with named human resolution.
- Ticket ownership, priority and status updates.
- Blockers with owners, due dates, resolution notes, and linked ticket status.
- Follow-up assignments and completion.
- Closure checks for approved PRDs, completed tickets, resolved conflicts, blockers, and follow-ups.
- Five executable assignment evaluation scenarios with measurable mock-mode scores.
- Individual workspace accounts, signed bearer sessions, five roles, server-side route permissions, requester issue ownership, and audited user/role changes.
- Request IDs, structured request logs, Prometheus-compatible HTTP metrics, and an optional additional shared API-key boundary.

See [requirement gathering](docs/REQUIREMENT_GATHERING.md), [classification](docs/CLASSIFICATION.md), [persistence and knowledge](docs/PERSISTENCE_AND_KNOWLEDGE.md), [bug investigation](docs/BUG_INVESTIGATION.md), [product management](docs/PRODUCT_MANAGEMENT.md), [evaluation and operations](docs/EVALUATION_AND_OPERATIONS.md), and the [implementation plan](docs/IMPLEMENTATION_PLAN.md).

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

### First workspace setup and sign-in

Start both servers as shown below, then open the frontend. On a fresh database, Orbit displays a one-time setup form for creating the first workspace administrator. The bootstrap endpoint closes after the first account is created.

The administrator can then open Settings to create accounts and assign roles. Passwords must contain at least 12 characters. Sessions use short-lived signed bearer tokens; the user's current role and active status are read from the database on each request.

| Role | Main permissions |
|---|---|
| Requester | Submit issues and read/reply only to their own issues; search knowledge |
| Engineer | Read workspace issues, update engineering tickets, manage engineering blockers |
| Product manager | Generate PRDs, create requirement conflicts, manage blockers/follow-ups, ingest knowledge |
| Stakeholder | Make PRD decisions, resolve conflicts, manage follow-ups, close completed issues |
| Admin | All application permissions and workspace user administration |

### Optional API access key

Set `APP_API_ACCESS_TOKEN` to a long random secret in `.env`. When configured, all `/api/v1/*` endpoints require an `X-API-Key` header. `/health`, `/metrics`, and the OpenAPI documentation remain public.

This is an additional shared-key gate. User identity and role permissions are enforced separately through bearer authentication on business endpoints.

## Model and embedding configuration

The default `APP_LLM_PROVIDER=mock` and `APP_EMBEDDING_PROVIDER=mock` work without API keys. Mock embeddings are deterministic hashed-token vectors and are only a local lexical baseline.

For Gemini or OpenAI, install the corresponding optional requirements file, configure `APP_LLM_PROVIDER`, `APP_LLM_MODEL`, `APP_EMBEDDING_PROVIDER`, `APP_EMBEDDING_MODEL`, and the relevant API key in `.env`. Never commit API keys.

## Frontend

A React + TypeScript workspace is available in `frontend/`. It includes the issue dashboard, conversational requirement gathering, investigation view, product planning, PRD approval, ticket status updates, and knowledge search.

Run the API from the repository root:

```bash
uvicorn backend.app.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The frontend connects to `http://localhost:8000` by default. Configure the API URL and optional shared API key in the interface Settings. See [frontend setup](frontend/README.md) for details.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/v1/auth/bootstrap-status` | Check for first-admin setup |
| POST | `/api/v1/auth/bootstrap` | One-time initial admin creation |
| POST | `/api/v1/auth/login` | Sign in |
| GET | `/api/v1/auth/me` | Current identity and role |
| GET/POST | `/api/v1/auth/users` | Admin-only user listing and creation |
| PATCH | `/api/v1/auth/users/{user_id}` | Admin-only role/status update |
| GET | `/metrics` | Prometheus-compatible in-process request metrics |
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

## Tests and evaluation

Run the test suite:

```bash
python -m pytest -v
```

Run the five assignment evaluation scenarios and write a report:

```bash
python -m backend.app.evaluation.runner --output artifacts/evaluation-report.json
```

Use a dedicated development database for evaluation. The runner creates issue and knowledge records and does not clear the configured database.

GitHub Actions runs the suite against PostgreSQL 16, executes the five scenarios, and uploads the JSON evaluation report as a workflow artifact.

## Observability

Every HTTP request receives an `X-Request-ID` response header and produces a structured JSON log containing the request ID, method, route template, status, and duration. Request bodies, query strings, and API keys are not logged.

`GET /metrics` exposes in-process Prometheus counters. They reset when the application process restarts and are not shared across multiple workers.

## Current limitations

- Mock requirement, classification, bug-fix, and product-planning agents are deterministic demonstrations. Configure a real LLM provider for model-generated reasoning.
- Evaluation metrics are repeatable assignment regression checks; they do not measure real-provider quality statistically.
- Product ownership names are supplied explicitly; the system does not infer real staff or create assignments in external project trackers.
- Authentication is a local workspace-account implementation using PBKDF2 password hashing and signed bearer sessions. Set APP_AUTH_SECRET (32+ characters) for stable sessions across restarts; without it, the development server uses a process-local random key and requires sign-in again after a restart.
- This prototype does not yet include email verification, password reset, MFA, SSO, refresh-token rotation, or enterprise account recovery.
- Conflicts discovered by retrieval or entered by users require human resolution. The prototype's retrieval conflict signal is limited and should not be treated as a complete policy contradiction detector.
- Bug investigation is restricted to one seeded collection-summary defect and one allowlisted file. Its workspace is filesystem/process-level isolation, not a hardened container boundary.
- Mock embeddings use feature hashing, not semantic embeddings. Similarity ranking currently loads active vectors into Python; use pgvector before scaling.
- SQLAlchemy `create_all` is used for the prototype; managed Alembic migrations are still required.

## Engineering principles

1. Every issue has database-backed state, messages, and audit events.
2. Agents share structured state and cite concrete evidence.
3. External actions are bounded by explicit permissions.
4. PRDs, tickets, and code fixes remain proposals until validated or approved by a person.
5. Conflicts, decisions, blockers, follow-ups, and closure checks are auditable.
