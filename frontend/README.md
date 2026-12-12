# Orbit frontend

React + TypeScript + Vite interface for the Autonomous AI Product & Engineering Agent.

## Run locally

Start FastAPI from the repository root:

```bash
uvicorn backend.app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The default API URL is http://localhost:8000. Change the API URL and optional shared API key from Settings.

For a different API origin, set VITE_API_BASE_URL in frontend/.env.local.

## Screens and workflows

- Overview dashboard backed by persisted issue summaries.
- Issues list, search, filters, issue detail, conversational requirement gathering and reclassification after new evidence.
- Bug investigation evidence, proposed patch status and sandbox test result.
- Product planning with PRD generation, stakeholder approval/rejection/change requests, conflict resolution, ticket ownership/priority/status, blockers, follow-ups and closure.
- Knowledge document ingestion, source metadata, entity keys, search, possible-conflict and stale-source indicators.
- API health indicator and configurable API URL / optional API key.

The API key setting matches the backend's shared-key gate. It is not user authentication or role-based access control.
