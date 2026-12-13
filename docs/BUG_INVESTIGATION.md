# Autonomous bug investigation

## End-to-end behaviour

After requirement gathering and classification, bug-classified issues are routed to the bug investigation node. Other categories do not enter this path.

The investigation agent collects four independent observations:
1. API response from the fixed local collection-summary endpoint.
2. Read-only SQL totals grouped by payment status.
3. Recent application log lines.
4. Allowlisted source code for the summary calculation.

It compares the API-reported total with the database's settled-payment total. A mismatch triggers a constrained patch proposal.

## Seeded defect

The demonstration collection app has:
- Settled payments: INR 100 + INR 250 = INR 350.
- Pending payments: INR 40.
- Reversed payments: INR 10.

The intended API metric is total collected, which includes settled payments. The seeded defect filters the SQL sum using `status = 'pending'`, and the response labels the counted status as pending. The correct behaviour is to use settled payments.

## Proposed patch and QA

The default mock proposer deterministically suggests the expected one-file correction. With a real LLM configured, a structured-output fixer proposes the replacement source file using the observed API/database/log evidence.

The patch tool enforces a strict allowlist:
- Only `sandbox/collection_app/summary.py` can be patched.
- Only the verified pending-to-settled filter and response-label correction is accepted.
- The source is copied into a unique workspace under `data/bug-investigations/workspaces`.
- The original source tree is not modified.

The isolated workspace runs the collection acceptance tests with a timeout. The report records the test output and a diff.

## Graph routing

```text
Requirement gathering
        |
        v
Classification
        |
        +---- bug ----------------> Bug investigation
        |                               |
        |                               v
        |                         Propose isolated patch
        |                               |
        |                               v
        |                         Run acceptance tests
        |                               |
        |                               v
        |                         Human review required
        |
        +---- other categories ------> End of current workflow
```

If the isolated tests pass, the issue status becomes `fix_proposed_pending_review`. Otherwise it becomes `bug_investigation_needs_review`.

## Tool restrictions

- No arbitrary network access or URL parameter.
- Database access is read-only, limited to the SQLite sandbox database and the `payments` table.
- SQL writes, multiple statements, and non-allowlisted tables are rejected.
- Source reads are allowlisted.
- Patch destination is allowlisted and patch content is constrained.
- The test runner executes only the sandbox acceptance test file, with a 25-second timeout and a reduced environment.
- No production system is modified.

## Important limitations

This is an end-to-end demonstration against one seeded defect, not a general-purpose autonomous software engineer. The default proposer is deterministic. The real LLM proposer is provider-backed, but its patch is still subject to strict validation.

The workspace provides filesystem isolation and a bounded subprocess; it is not a hardened container or operating-system security boundary. Human review is mandatory before any patch could be integrated. The current implementation does not create a Git commit or pull request and does not deploy code.
