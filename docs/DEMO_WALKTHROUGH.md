# End-to-end demo walkthrough

This is a recording script and checklist for the assignment demonstration. It is not a recording; capture the walkthrough separately using your screen recorder.

## Before recording

1. Use a clean checkout of the `setup` branch.
2. Create and activate the Python 3.12 virtual environment.
3. Install `requirements.txt`.
4. Start PostgreSQL with `docker compose up -d db`, or use a dedicated SQLite database in the environment file.
5. Keep `APP_LLM_PROVIDER=mock` and `APP_EMBEDDING_PROVIDER=mock` for a deterministic demo without API keys.
6. Leave `APP_API_ACCESS_TOKEN` empty for a local recording, or configure it and enter the key under frontend Settings.
7. Start the API from the repository root:

   ```bash
   uvicorn backend.app.main:app --reload
   ```

8. In a second terminal, start the React frontend:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

9. Open [http://localhost:5173](http://localhost:5173). The frontend connects to `http://localhost:8000` by default. Use Settings to change the API URL or enter the optional shared API key.
10. Keep [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) and a terminal available for API operations not exposed in the interface, tests and evaluation.

Do not show the environment file, API keys, passwords, personal data, or private repository credentials in the recording.

## Suggested 8–10 minute sequence

### 1. Introduce the workspace (about 1 minute)

Explain the flow: a user submits a natural-language issue, the agent clarifies requirements, classifies the request, retrieves organisational knowledge, then routes it to bug investigation or product planning. Decisions and ownership data are persisted.

Show the Overview dashboard and point out that its counts and recent issues are loaded from the backend API, not sample data. Briefly show the API health indicator.

### 2. Submit and clarify an ambiguous bug (about 1–2 minutes)

In the UI, select **New issue** and submit:

```text
The checkout payment flow sometimes fails.
```

Open the issue detail. Show the agent's follow-up question, then answer it in the conversation panel until requirements are complete.

Show the final bug classification and investigation report. Point out the API observation, read-only database totals, logs, source evidence, proposed patch diff, and sandbox test result. Emphasise that the patch remains in an isolated workspace and still needs human review.

### 3. Demonstrate reclassification after new evidence (about 1 minute)

Create a product request such as:

```text
We need a better way for customers to schedule report exports.
```

Answer the clarifying questions until it is classified as a feature request. Then continue the same issue conversation with a clarification that the capability already exists but returns an error.

Show the updated classification and the timeline events. Explain that the earlier classification is retained in the audit timeline and the latest classification reflects the new evidence.

### 4. Generate a PRD and manage engineering work (about 1–2 minutes)

Open **Product planning** for the feature request. Generate the versioned PRD and engineering tickets.

Show the draft status and record a stakeholder decision. Demonstrate that the UI supports approval, rejection or a request for changes. Assign a ticket owner, update priority and change ticket status.

### 5. Knowledge ingestion and conflict resolution (about 1 minute)

Open **Knowledge base** and add two business-rule documents with the same entity key but different retention values, for example seven days and thirty days. Search for the relevant phrase and show the possible-conflict signal.

For a PRD with an associated open conflict, open the product plan and show the conflict record. Enter the stakeholder and the agreed resolution. The PRD approval process remains subject to the backend conflict checks.

### 6. Blockers, follow-ups and closure (about 1 minute)

In Product planning, create a blocker and an owned follow-up. Show them in the management panel, resolve the blocker and complete the follow-up. Mark all tickets done and record approval for the latest PRD.

Show the closure validation requirements. When the backend reports the issue as eligible, use **Close issue** to submit the closure request.

### 7. Evaluation, recovery and observability (about 1–2 minutes)

Run from the repository root:

```bash
python -m pytest -v
python -m backend.app.evaluation.runner --output artifacts/evaluation-report.json
```

Show the five scenario results and the aggregate metrics:
- Scenario pass rate.
- Classification accuracy.
- Requirement completeness.
- Tool success rate.
- Recovery success rate.

Explain the injected invalid first patch: the sandbox rejects it, the bounded deterministic fallback is tried once, tests pass, and the original source remains unchanged.

Finish with `GET /metrics` and a response `X-Request-ID` header to demonstrate request observability. Swagger at `/docs` remains available for inspection of the API contracts.

## Evidence to capture

- The dashboard with real persisted issue counts.
- The issue conversation and `next_question_field`.
- A bug classification and investigation evidence report.
- A PRD draft and generated engineering tickets.
- The reclassification timeline showing both decisions.
- Knowledge document ingestion and a possible-conflict signal.
- A conflict resolution recorded by a stakeholder.
- Ticket owner, priority and status changes.
- Blocker/follow-up and closure validation responses.
- Evaluation JSON with all five scenarios passing.
- CI run with pytest, scenario evaluation, frontend production build and uploaded `agent-evaluation-report` artifact.
- `/metrics` output and a request ID header.

## Honest scope notes for the presentation

- Default mock agents are deterministic demonstration agents, not live LLM reasoning. The provider adapters can be configured separately.
- The bug investigation and recovery demo only covers the single seeded collection-summary defect.
- The shared API key is a basic access gate, not full user identity or role-based authorization.
- The frontend is a local prototype; deploy it behind a configured production API origin and identity layer before exposing it publicly.
- A real recorded video must be made separately; this document only provides the script.
