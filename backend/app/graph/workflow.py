from langgraph.graph import END, START, StateGraph

from backend.app.graph.nodes import register_issue
from backend.app.graph.state import IssueState


def build_issue_graph():
    """Build and compile the initial issue-intake graph."""

    builder = StateGraph(IssueState)
    builder.add_node("register_issue", register_issue)
    builder.add_edge(START, "register_issue")
    builder.add_edge("register_issue", END)
    return builder.compile()


issue_graph = build_issue_graph()
