# Orbit frontend

React + TypeScript + Vite interface for the Autonomous AI Product & Engineering Agent.

## Run locally

Start FastAPI from the repository root:

    uvicorn backend.app.main:app --reload

In another terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. The default API URL is http://localhost:8000. Change the API URL and optional shared API key from Settings.

For a different API origin, set VITE_API_BASE_URL in frontend/.env.local.

## Screens

- Overview dashboard backed by the persisted issue list.
- Issues list, search, filters, requirement conversation and timeline.
- Bug investigation evidence and sandbox test result.
- Product planning with PRD generation, stakeholder approval and ticket status updates.
- Organisational knowledge search.
- API health indicator and configurable API URL / optional API key.

The API key setting matches the backend's shared-key gate. It is not user authentication or role-based access control.
