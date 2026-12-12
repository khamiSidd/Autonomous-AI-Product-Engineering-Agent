from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from backend.app.agents.requirement_agent import build_requirement_analyzer
from backend.app.core.config import settings
from backend.app.graph.nodes import build_requirement_node
from backend.app.graph.state import IssueState


def build_issue_graph(analyzer=None):
    """Compile the issue requirement-gathering graph with thread memory."""

    requirement_analyzer = analyzer or build_requirement_analyzer(settings)
    builder = StateGraph(IssueState)
    builder.add_node(
        "gather_requirements",
        build_requirement_node(requirement_analyzer),
    )
    builder.add_edge(START, "gather_requirements")
    builder.add_edge("gather_requirements", END)

    # In-memory checkpointing preserves conversation state between API calls
    # while the process is running. Durable database storage is a later milestone.
    return builder.compile(checkpointer=InMemorySaver())


issue_graph = build_issue_graph()
