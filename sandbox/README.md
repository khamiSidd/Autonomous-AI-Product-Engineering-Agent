# Bug investigation sandbox

The sandbox will contain a small collection-management application with deterministic, intentionally seeded defects.

Planned safety boundary:
- The agent may inspect sandbox source, logs, API responses, and seeded data.
- Proposed code changes are applied only in an isolated working copy.
- Tests must pass before a patch can be proposed for human review.
- No production credentials or production write access are used by the sandbox.
