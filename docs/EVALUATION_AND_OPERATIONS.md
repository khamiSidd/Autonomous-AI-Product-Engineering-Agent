# Evaluation and operations

## Five assignment scenarios

Run the deterministic evaluation suite with:

```bash
python -m backend.app.evaluation.runner --output artifacts/evaluation-report.json
```

The command exits unsuccessfully if any scenario fails and emits a JSON report with scenario details and aggregate metrics. The configured database is used; run evaluations against a dedicated development database so generated issue and knowledge records do not mix with production data.

The suite covers:

1. **Ambiguous bug:** an incomplete malfunction report triggers a follow-up question; after clarification it is classified as a bug and sent through the sandbox investigation path.
2. **Ambiguous requirement:** an underspecified feature request is clarified before classification.
3. **Incorrect initial classification:** a feature is reclassified as a bug after the requester explains that an existing capability is failing; the audit history retains both decisions.
4. **Conflicting knowledge:** two source records disagree on a business rule. The PRD is flagged for conflict review, approval is blocked, and a named stakeholder decision resolves the conflict.
5. **Failed autonomous fix and recovery:** an intentionally invalid first patch is rejected by the sandbox boundary; one deterministic fallback for the known seeded defect is staged and tested successfully. The original source remains unchanged.

## Metrics

The JSON report includes:

- `scenario_pass_rate`: passed scenarios divided by the five required scenarios.
- `classification_accuracy`: correct final categories divided by scenarios with an expected category.
- `requirement_completeness`: average fraction of the scenario's relevant required fields populated at completion.
- `tool_success_rate`: successful or safely rejected bounded tool operations divided by attempted operations. An invalid patch rejected by the sandbox counts as a successful enforcement action.
- `recovery_success_rate`: recovered injected failure cases divided by cases where recovery was attempted.

These are deterministic mock-mode assignment regression metrics, not statistical evaluations of real LLM-provider quality.

## Continuous integration

GitHub Actions runs pytest against PostgreSQL 16, then executes all five evaluation scenarios and uploads `evaluation-report.json` as the `agent-evaluation-report` workflow artifact. A failed scenario fails the workflow.

## Request observability

Every HTTP request produces a structured JSON log with a generated request ID, method, route template, status code, and duration. The middleware does not log request bodies, query strings, API keys, or raw user identifiers.

Responses include an `X-Request-ID` header. `GET /metrics` exposes in-process Prometheus text metrics:

- `agent_http_requests_total`
- `agent_http_request_duration_seconds_sum`
- `agent_http_request_duration_seconds_count`

Route-template labels are used rather than raw paths to avoid high-cardinality issue IDs. Metrics reset on process restart and are not shared between workers.

## API access boundary

Set `APP_API_ACCESS_TOKEN` in `.env` to enable a shared API key. When configured, every `/api/v1/*` endpoint requires:

```http
X-API-Key: your-shared-secret
```

The token comparison uses a constant-time comparison. `/health`, `/metrics`, and the OpenAPI documentation remain public.

This is a shared-secret gate, not user authentication, identity management, stakeholder authorisation, or role-based access control. Use HTTPS, store the secret in a secret manager, rotate it, and add identity/role controls before exposing sensitive endpoints to multiple users. The local development configuration leaves the key empty for convenience.

## Local setup and demo

Use Python 3.12, install `requirements.txt`, configure PostgreSQL or an isolated SQLite database, and start the API:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
uvicorn backend.app.main:app --reload
```

Explore the API at `http://127.0.0.1:8000/docs`, health at `/health`, and metrics at `/metrics`.

For an end-to-end walkthrough, demonstrate:
1. Submit an ambiguous bug report and answer follow-up questions.
2. Submit a new feature request and generate a PRD with engineering tickets.
3. Add two conflicting knowledge records and show approval blocked pending stakeholder resolution.
4. Reclassify a feature request after clarifying an existing capability is broken.
5. Run the evaluation suite and show the JSON report and CI artifact.

A recorded walkthrough remains a manual deliverable; the repository does not claim that a video has been recorded.


## Role-based access control

Issue, product-management, and knowledge APIs require a valid bearer session. The server loads the active user and current role from the database on each request. Requesters are restricted to issues they created. Role changes and account suspension therefore take effect without waiting for the bearer token to expire.

The workspace demo includes requester, engineer, product manager, stakeholder, and admin roles. A one-time `POST /api/v1/auth/bootstrap` endpoint creates the first admin; it closes permanently after the workspace is claimed. Admins create subsequent accounts and assign roles. Administrative user creation and role/status changes are recorded in the `access_audit` table.

Set `APP_AUTH_SECRET` to at least 32 random characters for stable sessions across restarts. If it is empty, a process-local random key is used for local development and users must sign in again after a backend restart.

This is an assignment-scale local authentication implementation, not a complete enterprise identity platform. Before production use, add HTTPS, managed secrets, password reset, email verification, MFA/SSO as required, refresh-token/session revocation, rate limiting, and security review of the role matrix.
