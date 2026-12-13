# Product management and ownership

## PRD generation

A completed issue can be converted into a versioned product requirements document. The generator uses the issue description, structured requirement profile, classification, optional bug-investigation report, and retrieved organisational knowledge.

Each PRD stores a source snapshot so a later reader can see which issue facts and knowledge records informed that version. Re-running generation creates a new version; previous non-final drafts are marked superseded. PRDs are drafts by default.

In mock mode, a deterministic template generator creates the PRD and 2-3 initial engineering tickets. When a supported LLM provider is configured, structured model output can generate the draft. Neither generator can approve its own output.

## Engineering tickets and ownership

Each PRD has linked tickets with type, description, priority, acceptance criteria, dependencies, owner, and status. Owners are empty until an authorised project participant supplies a name through the API. Ticket updates are recorded as issue timeline events.

Ticket status values are `open`, `in_progress`, `blocked`, and `done`. Creating a blocker against a ticket moves that ticket to `blocked`; resolving its final open blocker returns it to `in_progress`, after which a person can mark it done.

## Stakeholder decisions

The decision endpoint records the named stakeholder, decision, comment, and timestamp. Decisions can be `approved`, `rejected`, or `request_changes`. Approval is rejected while any requirement conflict linked to that PRD is open.

This prototype records stakeholder identity as supplied data. It does not authenticate the stakeholder or enforce role-based permissions; that is a remaining security milestone.

## Conflicting requirements

A conflict may be recorded from retrieved knowledge flagged as a possible conflict or entered explicitly by a user. It contains a description, supporting source identifiers, status, resolution note, resolving stakeholder, and resolution timestamp.

An open conflict moves the PRD to `needs_conflict_review`. A named stakeholder must explicitly resolve it before PRD approval. The agent does not choose which contradictory business rule is authoritative.

The current retrieval conflict signal is intentionally conservative and limited; a missing flag does not prove that no conflict exists.

## Blockers and follow-ups

Blockers have a type (dependency, technical, resource, decision, or external), optional linked ticket, owner, due date, status, and resolution note. A blocker must have a resolution note before it can be marked resolved.

Follow-ups require a named owner and message, and may be linked to a ticket with a due date. A pending follow-up must be explicitly completed.

## Closure validation

The closure endpoint evaluates the latest PRD and all delivery records. It refuses closure unless:
1. A latest PRD exists and is approved.
2. All requirement conflicts on the latest PRD are resolved.
3. The latest PRD has at least one engineering ticket and every such ticket is done.
4. No blocker for the issue remains open.
5. No follow-up for the issue remains pending.

The validation response lists the outstanding requirements. Passing the validation changes issue status to `closed` and writes an audit event.

## API sequence

A typical flow is:

1. Complete issue requirement gathering and classification.
2. Generate a PRD and ticket set.
3. Record or resolve requirement conflicts.
4. Record a stakeholder decision.
5. Assign owners and update ticket status.
6. Record and resolve blockers; create and complete follow-ups.
7. Read the management summary and call the closure endpoint after all checks pass.

All endpoints are available under `/api/v1/product`; inspect `/docs` for exact request bodies.
