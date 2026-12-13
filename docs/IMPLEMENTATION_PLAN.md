# Implementation plan

## Milestone 0 — Repository foundation

- [x] Create repository and project documentation
- [x] Establish FastAPI application layout
- [x] Add a typed LangGraph issue state
- [x] Add the first issue-intake graph node
- [x] Add initial API and workflow tests

## Milestone 1 — Requirement gathering

- [x] Add a structured requirement profile
- [x] Add a continuing conversation per issue
- [x] Preserve conversation state between API requests
- [x] Add contextual follow-up question generation
- [x] Add provider-neutral structured LLM integration
- [x] Add tests for issue creation, follow-up messages, retrieval, and invalid input
- [x] Verify the requirement-gathering workflow in GitHub Actions

## Milestone 2 — Classification

- [x] Add the five assignment classification categories
- [x] Run classification only after requirement gathering is complete
- [x] Record rationale, evidence, confidence, and human-review flag
- [x] Require an existing issue reference before classifying a request as duplicate
- [x] Add deterministic demo and structured LLM classifier implementations
- [x] Add category and end-to-end routing tests

## Milestone 3 — Persistence and knowledge

- [x] Persist issue snapshots, conversations, and decision events in SQL
- [x] Resume conversations from database state after application restarts
- [x] Add source-aware knowledge document ingestion
- [x] Add embedding-based retrieval and supply retrieved context to LLM prompts
- [x] Retrieve historical issue candidates for duplicate classification
- [x] Track source timestamps, versions, supersession, staleness, and possible conflicts
- [x] Add PostgreSQL-backed CI and knowledge/persistence tests
- [ ] Replace prototype schema creation with managed Alembic migrations
- [ ] Move similarity ranking into pgvector before scaling the knowledge corpus

## Milestone 4 — Bug investigation sandbox

- [x] Build a sample collection application with deterministic, seeded defects
- [x] Add bounded tools for logs, API inspection, database queries, and repository reads
- [x] Diagnose a mismatch using API, database, log, and source evidence
- [x] Propose a constrained patch in an isolated working copy
- [x] Run sandbox acceptance tests against the proposed patch
- [x] Route bug-classified issues through the investigation node
- [x] Require human review after tests pass
- [ ] Generalise investigation beyond the seeded collection example and add OS/container-level isolation

## Milestone 5 — Product management and ownership

- [x] Generate versioned PRDs and engineering tickets from completed requirements
- [x] Record explicit stakeholder decisions; keep generated artifacts in draft until approved
- [x] Record conflicting requirements and require accountable human resolution before approval
- [x] Track ticket ownership, status, priority, blockers, and follow-ups
- [x] Enforce closure validation for approved PRD, completed tickets, resolved blockers, and completed follow-ups

## Milestone 6 — Evaluation and delivery

- [x] Add executable deterministic evaluations for all five assignment demonstrations
- [x] Measure classification accuracy, requirement completeness, tool success, and recovery success
- [x] Add request IDs, structured request logs, and Prometheus-compatible HTTP metrics
- [x] Add optional API-key protection for `/api/v1` endpoints and document the security boundary
- [x] Document local evaluation, setup, API security, observability, and limitations
- [x] Prepare an end-to-end recording script and evidence checklist
- [ ] Record the end-to-end demo and evaluate real-provider model quality
