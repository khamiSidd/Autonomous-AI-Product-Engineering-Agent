# Implementation plan

## Milestone 0 — Repository foundation

- [x] Create repository and project documentation
- [x] Establish FastAPI application layout
- [x] Add a typed LangGraph issue state
- [x] Add the first issue-intake graph node
- [ ] Run the test suite in an environment with project dependencies installed

## Milestone 1 — Requirement gathering and classification

- [ ] Add conversation and requirement models
- [ ] Detect missing information and generate contextual follow-up questions
- [ ] Add an LLM provider adapter with structured output
- [ ] Classify requests into bug, feature, enhancement, configuration/operational issue, or duplicate
- [ ] Support classification revision when new evidence arrives

## Milestone 2 — Persistence and knowledge

- [ ] Persist issues, messages, state snapshots, and decision events
- [ ] Add a retrieval layer for historical issues and product documentation
- [ ] Track source, timestamp, and freshness for retrieved knowledge

## Milestone 3 — Bug investigation sandbox

- [ ] Build a sample collection application with deterministic, seeded defects
- [ ] Add bounded tools for logs, API inspection, database queries, and repository reads
- [ ] Propose patches in an isolated workspace
- [ ] Run tests and require human review before integration

## Milestone 4 — Product management and ownership

- [ ] Generate versioned PRDs and engineering tickets
- [ ] Add stakeholder approval and conflict handling
- [ ] Track blockers, status changes, follow-ups, and closure validation

## Milestone 5 — Evaluation and delivery

- [ ] Add scenario-based evaluations for all five assignment demonstrations
- [ ] Measure classification quality, requirement completeness, tool success, and recovery behaviour
- [ ] Add observability, access controls, setup instructions, and demo recording
