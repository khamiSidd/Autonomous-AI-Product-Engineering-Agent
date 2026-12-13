from langgraph.graph import END, START, StateGraph

from backend.app.agents.bug_investigation_agent import BugInvestigationAgent
from backend.app.agents.classification_agent import build_issue_classifier
from backend.app.agents.requirement_agent import build_requirement_analyzer
from backend.app.core.config import settings
from backend.app.graph.nodes import (
    build_bug_investigation_node,
    build_classification_node,
    build_requirement_node,
)
from backend.app.graph.state import IssueState


def build_issue_graph(
    analyzer=None,
    classifier=None,
    investigator=None,
):
    """Compile requirement gathering, classification, and safe bug investigation."""

    requirement_analyzer = analyzer or build_requirement_analyzer(settings)
    issue_classifier = classifier or build_issue_classifier(settings)
    bug_investigator = investigator or BugInvestigationAgent()

    builder = StateGraph(IssueState)
    builder.add_node(
        "gather_requirements",
        build_requirement_node(requirement_analyzer),
    )
    builder.add_node(
        "classify_issue",
        build_classification_node(issue_classifier),
    )
    builder.add_node(
        "investigate_bug",
        build_bug_investigation_node(bug_investigator),
    )
    builder.add_edge(START, "gather_requirements")

    def route_after_requirements(state: IssueState) -> str:
        return "classify" if state.get("is_complete", False) else "finish"

    builder.add_conditional_edges(
        "gather_requirements",
        route_after_requirements,
        {"classify": "classify_issue", "finish": END},
    )

    def route_after_classification(state: IssueState) -> str:
        category = (state.get("classification") or {}).get("category")
        return "investigate" if category == "bug" else "finish"

    builder.add_conditional_edges(
        "classify_issue",
        route_after_classification,
        {"investigate": "investigate_bug", "finish": END},
    )
    builder.add_edge("investigate_bug", END)
    return builder.compile()


issue_graph = build_issue_graph()
