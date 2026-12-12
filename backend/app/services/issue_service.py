from datetime import datetime, timezone
from uuid import uuid4

from backend.app.graph.workflow import issue_graph


def _thread_config(issue_id: str) -> dict:
    return {"configurable": {"thread_id": issue_id}}


def create_issue(description: str) -> dict:
    """Create an issue and start its requirement-gathering conversation."""

    issue_id = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    initial_state = {
        "issue_id": issue_id,
        "description": description,
        "status": "new",
        "created_at": now,
        "messages": [{"role": "user", "content": description}],
        "timeline": [
            {
                "event_type": "issue_created",
                "timestamp": now,
                "message": "Issue received from requester.",
            }
        ],
        "requirements": {},
        "missing_information": [],
        "next_question": None,
        "next_question_field": None,
        "is_complete": False,
        "analysis_summary": "",
        "analysis_confidence": 0.0,
        "similar_issues": [],
        "classification": None,
    }
    return issue_graph.invoke(initial_state, config=_thread_config(issue_id))


def get_issue(issue_id: str) -> dict | None:
    """Read the latest checkpoint for an issue conversation."""

    snapshot = issue_graph.get_state(_thread_config(issue_id))
    return snapshot.values or None


def add_issue_message(issue_id: str, message: str) -> dict | None:
    """Append a user message and continue the same LangGraph thread."""

    if get_issue(issue_id) is None:
        return None

    return issue_graph.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config=_thread_config(issue_id),
    )
