import operator
from typing import Annotated, TypedDict


class IssueState(TypedDict, total=False):
    """Shared state carried through the issue workflow graph."""

    issue_id: str
    description: str
    status: str
    created_at: str
    messages: Annotated[list[dict[str, str]], operator.add]
    timeline: Annotated[list[dict[str, str]], operator.add]
    requirements: dict
    missing_information: list[str]
    next_question: str | None
    next_question_field: str | None
    is_complete: bool
    analysis_summary: str
    analysis_confidence: float
    similar_issues: list[dict]
    knowledge_context: list[dict]
    classification: dict | None
    investigation_report: dict | None
