# Architecture decision log

This file records significant design choices. Add a dated entry whenever an approach is accepted, rejected, or changed.

## 2026-12-12 — Start with a typed shared issue state

**Decision:** Use a LangGraph StateGraph with a typed IssueState as the first orchestration boundary.

**Reasoning:** The assignment requires multiple capabilities to collaborate on one issue lifecycle. A shared, explicit state makes inputs and outputs between nodes inspectable and testable.

**Alternatives considered:**
- A single large LLM prompt: rejected because it hides workflow transitions and makes individual stages difficult to test.
- Independent agents with separate conversation histories: rejected because they can drift or lose agreed context.

**Current limitation:** The first graph only registers issue intake. It does not yet call an LLM, persist data, or classify the request. Those are subsequent milestones.


## 2026-12-12 — Persist full issue snapshots in SQL

**Decision:** Keep the graph stateless between API calls. Load the latest issue snapshot from SQL, invoke the graph with the complete state, and persist the updated snapshot plus ordered message and event rows.

**Reasoning:** Process-local LangGraph checkpoints disappear when the server restarts. Database-owned state makes the conversation durable and allows the same workflow to run across API workers.

**Trade-off:** The complete snapshot is stored as JSON for fast reconstruction, while messages and events are also normalised into separate tables for querying and audit.

## 2026-12-12 — Use source-aware knowledge records

**Decision:** Store product documents, PRDs, business rules, and historical issues with source type, source ID, source update date, ingestion date, version, supersession and metadata.

**Reasoning:** Retrieval must expose provenance and freshness rather than treating every text chunk as equally authoritative.

**Trade-off:** The initial retrieval service loads embeddings into Python and ranks them with cosine similarity. This is bounded to a small assignment corpus; pgvector or a vector service is required before scaling.

## 2026-12-12 — Keep mock embeddings deterministic

**Decision:** Use deterministic hashed-token embeddings in mock mode and provider-backed embeddings when configured.

**Reasoning:** Tests and demos should run without API keys or network access, while production-like RAG can use semantic embeddings from the selected provider.

**Limitation:** Hashed-token embeddings are a lexical baseline, not a substitute for semantic embeddings.
