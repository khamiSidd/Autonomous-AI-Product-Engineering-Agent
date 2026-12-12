from datetime import datetime, timezone

from backend.app.agents.bug_investigation_agent import BugInvestigationAgent
from backend.app.agents.classification_agent import IssueClassifier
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
            knowledge_context=state.get("knowledge_context", []),
        )
        now = datetime.now(timezone.utc).isoformat()
        complete = analysis.is_complete
        status = "requirements_complete" if complete else "collecting_requirements"
        assistant_messages = (
            [{"role": "assistant", "content": analysis.next_question}]
            if analysis.next_question else []
        )
        event = {
            "event_type": "requirements_updated",
            "timestamp": now,
            "message": (
                "Requirement gathering completed."
                if complete
                else "A contextual follow-up question was generated."
            ),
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


def build_classification_node(classifier: IssueClassifier):
    """Create a node that classifies only sufficiently clarified issues."""

    def classify_issue(state: IssueState) -> dict:
        if not state.get("is_complete", False):
            raise ValueError("Cannot classify an issue before requirements are complete.")

        result = classifier.classify(
            description=state["description"],
            requirements=state.get("requirements", {}),
            messages=state.get("messages", []),
            similar_issues=state.get("similar_issues", []),
            knowledge_context=state.get("knowledge_context", []),
        )
        now = datetime.now(timezone.utc).isoformat()
        status = (
            "classification_needs_review"
            if result.needs_human_review
            else "classified"
        )
        event = {
            "event_type": "issue_classified",
            "timestamp": now,
            "message": (
                f"Issue provisionally classified as '{result.category}'."
                if result.needs_human_review
                else f"Issue classified as '{result.category}'."
            ),
        }
        return {
            "classification": result.model_dump(),
            "status": status,
            "timeline": [event],
        }

    return classify_issue


def build_bug_investigation_node(investigator: BugInvestigationAgent):
    """Create a node that only investigates issues classified as bugs."""

    def investigate_bug(state: IssueState) -> dict:
        if (state.get("classification") or {}).get("category") != "bug":
            raise ValueError("Bug investigation can only run for bug-classified issues.")

        report = investigator.investigate(state)
        now = datetime.now(timezone.utc).isoformat()
        status = (
            "fix_proposed_pending_review"
            if report.get("status") == "fix_proposed_tests_passed"
            else "bug_investigation_needs_review"
        )
        event = {
            "event_type": "bug_investigation_completed",
            "timestamp": now,
            "message": (
                "A proposed sandbox fix passed acceptance tests and is awaiting human review."
                if report.get("status") == "fix_proposed_tests_passed"
                else f"Bug investigation finished with status '{report.get('status')}'."
            ),
        }
        return {
            "investigation_report": report,
            "status": status,
            "timeline": [event],
        }

    return investigate_bug
