from datetime import datetime, timezone

from backend.app.agents.requirement_agent import RequirementAnalyzer
from backend.app.graph.state import IssueState


def build_requirement_node(analyzer: RequirementAnalyzer):
    """Create a graph node with an injected requirement analyzer."""

    def gather_requirements(state: IssueState) -> dict:
        analysis = analyzer.analyze(
            description=state["description"],
            messages=state.get("messages", []),
            current_profile=state.get("requirements", {}),
            last_question_field=state.get("next_question_field"),
        )

        now = datetime.now(timezone.utc).isoformat()
        complete = analysis.is_complete
        status = "requirements_complete" if complete else "collecting_requirements"

        assistant_messages = []
        if analysis.next_question:
            assistant_messages.append(
                {"role": "assistant", "content": analysis.next_question}
            )

        event_message = (
            "Requirement gathering completed."
            if complete
            else "A contextual follow-up question was generated."
        )
        event = {
            "event_type": "requirements_updated",
            "timestamp": now,
            "message": event_message,
        }

        return {
            "requirements": analysis.profile.model_dump(),
            "missing_information": analysis.missing_information,
            "next_question": analysis.next_question,
            "next_question_field": analysis.next_question_field,
            "is_complete": complete,
            "analysis_summary": analysis.summary,
            "analysis_confidence": analysis.confidence,
            "status": status,
            "messages": assistant_messages,
            "timeline": [event],
        }

    return gather_requirements
