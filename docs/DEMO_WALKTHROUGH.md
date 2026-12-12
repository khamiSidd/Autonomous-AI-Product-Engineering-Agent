# End-to-end demo walkthrough

This is a recording script and checklist for the assignment demonstration. It is not a recording; capture the walkthrough separately using your screen recorder.

## Before recording

1. Use a clean checkout of the setup branch.
2. Create and activate the Python 3.12 virtual environment.
3. Install requirements.txt.
4. Start PostgreSQL with docker compose up -d db, or choose a dedicated SQLite database in the environment file.
5. Keep APP_LLM_PROVIDER=mock and APP_EMBEDDING_PROVIDER=mock for a deterministic demo without API keys.
6. Leave APP_API_ACCESS_TOKEN empty for a local recording, or configure it and send X-API-Key in API requests.
7. Start the API with uvicorn backend.app.main:app --reload.
8. Open http://127.0.0.1:8000/docs and keep a terminal available for tests and evaluation.

Do not show the environment file, API keys, passwords, personal data, or private repository credentials in the recording.

## Suggested 8–10 minute sequence

### 1. Introduce the workflow (about 1 minute)

Explain the flow: a user submits a natural-language issue, the agent clarifies requirements, classifies the request, retrieves organisational knowledge, then routes it to bug investigation or product planning. Decisions and ownership data are persisted.

Show GET /health and the API documentation.

### 2. Ambiguous bug (about 1–2 minutes)

Submit this issue through POST /api/v1/issues:

~~~json
{
  "description": "The checkout payment flow sometimes fails."
}
~~~

Show that the response is incomplete and contains one follow-up question and a next_question_field. Answer the generated questions through POST /api/v1/issues/{issue_id}/messages until requirements are complete.

Show the final bug classification and investigation report. Point out the API observation, read-only database totals, logs, source evidence, proposed patch diff, and sandbox test result. Emphasise that the patch remains in an isolated workspace and still needs human review.

### 3. Ambiguous product requirement and PRD (about 1–2 minutes)

Submit:

~~~json
{
  "description": "We need a better way for customers to schedule report exports."
}
~~~

Answer the generated questions. Show the complete requirement profile and new-feature classification.

Call POST /api/v1/product/issues/{issue_id}/plans. Show the versioned PRD and generated engineering tickets. Point out that owners are blank until supplied by a stakeholder and the PRD remains a draft.

### 4. Conflicting knowledge (about 1 minute)

Ingest two knowledge records that share an entity_key but disagree on a rule. For example, one source states report exports are retained for seven days and a second source states thirty days.

Search the knowledge endpoint and show the possible-conflict signal. Generate a PRD for a related feature request. Attempting approval should return a conflict response until a stakeholder records a resolution.

Show the explicit conflict resolution and subsequent approval.

### 5. Reclassification (about 1 minute)

Complete a new-feature issue such as a CSV download request. Then add a clarification that the capability already exists but returns an error.

Show the updated bug category and both classification events in the issue timeline. Explain that the initial decision was revised based on new evidence rather than erased.

### 6. Ownership, blockers and closure (about 1 minute)

Show ticket assignment and status updates, create a blocker and a follow-up, and open the product-management summary endpoint. Demonstrate that closure is rejected while work remains outstanding. Resolve the blocker, complete the follow-up, mark all tickets done, and show closure validation pass.

### 7. Evaluation, recovery and observability (about 1–2 minutes)

Run:

~~~bash
python -m pytest -v
python -m backend.app.evaluation.runner --output artifacts/evaluation-report.json
~~~

Show the five scenario results and the aggregate metrics:
- Scenario pass rate.
- Classification accuracy.
- Requirement completeness.
- Tool success rate.
- Recovery success rate.

Explain the injected invalid first patch: the sandbox rejects it, the bounded deterministic fallback is tried once, tests pass, and the original source remains unchanged.

Finish with GET /metrics and a response X-Request-ID header to demonstrate request observability.

## Evidence to capture

- The issue conversation and next_question_field.
- A bug classification and investigation evidence report.
- A PRD draft and engineering tickets.
- A conflict that blocks approval, followed by stakeholder resolution.
- A reclassification timeline showing both decisions.
- Blocker/follow-up and closure validation responses.
- Evaluation JSON with all five scenarios passing.
- CI run with pytest, the scenario-evaluation step, and uploaded agent-evaluation-report artifact.
- /metrics output and a request ID header.

## Honest scope notes for the presentation

- Default mock agents are deterministic demonstration agents, not live LLM reasoning. The provider adapters can be configured separately.
- The bug investigation and recovery demo only covers the single seeded collection-summary defect.
- The shared API key is a basic access gate, not full user identity or role-based authorization.
- A real recorded video must be made separately; this document only provides the script.
