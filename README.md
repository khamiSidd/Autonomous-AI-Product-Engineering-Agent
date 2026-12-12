# Autonomous AI Product & Engineering Agent

An AI-native platform that turns natural-language business and operations requests into investigated, classified, tracked, and verifiable outcomes.

## Project status

**Milestone 0 — Repository foundation**

This repository is being developed incrementally. The first milestone establishes the application structure and engineering conventions. Agent workflows will be added in subsequent milestones.

## Planned capabilities

- Dynamic requirement gathering
- Request classification and reclassification
- Bug investigation in an isolated sandbox
- Product requirement document (PRD) generation
- Human approval and ownership workflows
- Historical knowledge retrieval
- Auditability, evaluation, and failure recovery

## Initial architecture

- **Backend:** Python + FastAPI
- **Orchestration:** LangGraph
- **Persistence:** PostgreSQL (planned)
- **Knowledge retrieval:** vector search (planned)
- **Frontend:** to be selected after the first backend milestone

The initial implementation will keep core domain logic independent of vendor-specific LLM APIs.

## Repository layout

```text
backend/
  app/
    api/
    core/
    graph/
    schemas/
    services/
    tools/
tests/
sandbox/
docs/
```

## Local setup

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate       # macOS / Linux
# .venv\\Scripts\\activate    # Windows PowerShell

pip install -r requirements.txt
cp .env.example .env
uvicorn backend.app.main:app --reload
```

The API health endpoint will be available at `http://127.0.0.1:8000/health`.

## Configuration

Copy `.env.example` to `.env` and provide credentials only when the corresponding integration is implemented. Never commit real API keys or secrets.

## Development principles

1. Every issue has a persistent, explicit workflow state.
2. Agents use shared state and typed interfaces rather than isolated chat histories.
3. External actions are performed through bounded tools with explicit permissions.
4. Code changes are tested in a sandbox; production changes require human approval.
5. Decisions, evidence, and state transitions are auditable.
6. AI outputs are treated as proposals until validated.

## Documentation

- [Architecture decisions](docs/decisions/README.md)
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md)

## License

To be decided.
