# Architecture decision log

This file records significant design choices. Add a dated entry whenever an approach is accepted, rejected, or changed.

## 2026-12-12 — Start with a typed shared issue state

**Decision:** Use a LangGraph StateGraph with a typed IssueState as the first orchestration boundary.

**Reasoning:** The assignment requires multiple capabilities to collaborate on one issue lifecycle. A shared, explicit state makes inputs and outputs between nodes inspectable and testable.

**Alternatives considered:**
- A single large LLM prompt: rejected because it hides workflow transitions and makes individual stages difficult to test.
- Independent agents with separate conversation histories: rejected because they can drift or lose agreed context.

**Current limitation:** The first graph only registers issue intake. It does not yet call an LLM, persist data, or classify the request. Those are subsequent milestones.
