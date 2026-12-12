from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from backend.app.agents.classification_agent import build_issue_classifier
from backend.app.agents.requirement_agent import build_requirement_analyzer
from backend.app.core.config import settings
from backend.app.graph.nodes import (
    build_classification_node,
    build_requirement_node,
)
from backend.app.graph.state import IssueState


def build_issue_graph(analyzer=None, classifier=None):
    """Compile requirement gathering and conditional classification."""

    requirement_analyzer = analyzer or build_requirement_analyzer(settings)
    issue_classifier = classifier or build_issue_classifier(settings)

    builder = StateGraph(IssueState)
    builder.add_node(
        "gather_requirements",
        build_requirement_node(requirement_analyzer),
    )
    builder.add_node(
        "classify_issue",
        build_classification_node(issue_classifier),
    )
    builder.add_edge(START, "gather_requirements")

    def route_after_requirements(state: IssueState) -> str:
        return "classify" if state.get("is_complete", False) else "finish"

    builder.add_conditional_edges(
        "gather_requirements",
        route_after_requirements,
        {
            "classify": "classify_issue",
            "finish": END,
        },
    )
    builder.add_edge("classify_issue", END)

    # In-memory checkpoints preserve conversations while the process is running.
    # Durable database storage is a later milestone.
    return builder.compile(checkpointer=InMemorySaver())


issue_graph = build_issue_graph()
