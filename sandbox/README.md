# Bug investigation sandbox

The sandbox contains a small collection-management application with a deterministic, intentionally seeded defect.

## Seeded data and defect

The SQLite database contains settled payments totalling INR 350, a pending payment of INR 40, and a reversed payment of INR 10.

The API endpoint `GET /api/collections/summary` is intended to report the settled-payment total. The source currently filters for pending payments, so the endpoint reports INR 40 instead of INR 350. The API also reports the status used by its calculation.

Acceptance tests are stored in `sandbox/collection_app/tests`. They assert the intended behaviour (INR 350 and status `settled`). These tests intentionally fail against the original seeded defect and are run against a proposed patch in a copied workspace, not as part of the repository-wide baseline suite.

## Investigation tools

The bug investigation agent can:
- Call the fixed local summary endpoint through FastAPI's test client.
- Run read-only `SELECT` queries against the sandbox `payments` table only.
- Read recent lines from the sandbox's own application log.
- Read source files from a short allowlist.
- Propose a tightly constrained correction to `summary.py`.
- Copy the sandbox into an isolated workspace and run only its acceptance tests there.

The tool does not accept arbitrary URLs, SQL write statements, shell commands, source paths, or patch targets.

## Safety boundary

- Proposed changes are applied only in a copied workspace under `data/bug-investigations/workspaces`.
- The original source and working tree are not modified by the investigation agent.
- A passing test result is only a candidate fix; the issue remains pending human review.
- No production credentials, production database writes, repository commits, pull requests, or deployments are performed.
- This is a bounded development demonstration, not a hardened OS/container isolation boundary. Do not run untrusted patches or expose this prototype as a public service.
