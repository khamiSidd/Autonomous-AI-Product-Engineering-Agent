from typing import TypedDict


class IssueState(TypedDict, total=False):
    """Shared state carried through the issue workflow graph."""

    issue_id: str
    description: str
    status: str
    created_at: str
    timeline: list[dict[str, str]]
