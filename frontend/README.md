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

Open http://localhost:5173. The default API URL is http://localhost:8000. On a new database, create the first workspace administrator from the one-time setup screen. Sign in with that account, then use Settings to create workspace users and assign roles. Set APP_AUTH_SECRET (32+ characters) in the backend .env to keep sessions valid across restarts.

For a different API origin, set VITE_API_BASE_URL in frontend/.env.local.

## Screens and workflows

- Overview dashboard backed by persisted issue summaries.
- Issues list, search, filters, issue detail, conversational requirement gathering and reclassification after new evidence.
- Bug investigation evidence, proposed patch status and sandbox test result.
- Product planning with PRD generation, stakeholder approval/rejection/change requests, conflict resolution, ticket ownership/priority/status, blockers, follow-ups and closure.
- Knowledge document ingestion, source metadata, entity keys, search, possible-conflict and stale-source indicators.
- Login and one-time first-admin setup; short-lived bearer sessions.
- Admin workspace member management with role assignment and account suspension.
- Role-aware navigation and controls, backed by server-side endpoint permissions.
- API health indicator and configurable API URL / optional additional API key.

The optional API key is an additional shared-secret gate. Individual accounts, roles, and endpoint permissions are handled by bearer authentication and backend RBAC.
