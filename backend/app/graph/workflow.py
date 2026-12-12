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
    """Compile a stateless graph; the database owns durable issue state.

    Each invocation receives the full persisted issue snapshot. This avoids
    relying on process-local LangGraph memory and lets a conversation resume
    after the API process restarts.
    """

    requirement_analyzer = analyzer or build_requirement_analyzer(settings)
    issue_classifier = classifier or build_issue_classifier(settings)

    builder = StateGraph(IssueState)
    builder.add_node("gather_requirements", build_requirement_node(requirement_analyzer))
    builder.add_node("classify_issue", build_classification_node(issue_classifier))
    builder.add_edge(START, "gather_requirements")

    def route_after_requirements(state: IssueState) -> str:
        return "classify" if state.get("is_complete", False) else "finish"

    builder.add_conditional_edges(
        "gather_requirements",
        route_after_requirements,
        {"classify": "classify_issue", "finish": END},
    )
    builder.add_edge("classify_issue", END)
    return builder.compile()


issue_graph = build_issue_graph()
