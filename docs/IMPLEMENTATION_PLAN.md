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
- [x] Preserve conversation state between API requests using a LangGraph checkpoint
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
- [ ] Connect duplicate candidate retrieval to historical issues

## Milestone 3 — Persistence and knowledge

- [ ] Persist issues, conversations, state snapshots, and decision events in a database
- [ ] Add retrieval for historical issues and product documentation
- [ ] Track source, timestamp, and freshness for retrieved knowledge
- [ ] Support evidence-based reclassification when new information arrives

## Milestone 4 — Bug investigation sandbox

- [ ] Build a sample collection application with deterministic, seeded defects
- [ ] Add bounded tools for logs, API inspection, database queries, and repository reads
- [ ] Propose patches in an isolated working copy
- [ ] Run tests and require human review before integration

## Milestone 5 — Product management and ownership

- [ ] Generate versioned PRDs and engineering tickets
- [ ] Add stakeholder approval and conflict handling
- [ ] Track blockers, status changes, follow-ups, and closure validation

## Milestone 6 — Evaluation and delivery

- [ ] Add scenario-based evaluations for all five assignment demonstrations
- [ ] Measure classification quality, requirement completeness, tool success, and recovery behaviour
- [ ] Add observability, access controls, setup instructions, and demo recording
