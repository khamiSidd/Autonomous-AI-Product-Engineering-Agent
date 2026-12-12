from datetime import datetime, timezone
from uuid import uuid4

from backend.app.graph.workflow import issue_graph


def create_issue(description: str) -> dict:
    """Run a new issue through the initial LangGraph intake workflow."""

    initial_state = {
        "issue_id": str(uuid4()),
        "description": description,
        "status": "new",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "timeline": [],
    }
    return issue_graph.invoke(initial_state)
