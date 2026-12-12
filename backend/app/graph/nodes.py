from backend.app.graph.state import IssueState


def register_issue(state: IssueState) -> dict:
    """Record that an issue has entered the system.

    This intentionally small node validates the LangGraph execution path.
    Requirement gathering and classification will be added as separate nodes.
    """

    event = {
        "event_type": "issue_received",
        "timestamp": state["created_at"],
        "message": "Issue intake recorded.",
    }
    return {
        "status": "received",
        "timeline": [*state.get("timeline", []), event],
    }
