from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, select

from backend.app.database.models import IssueEventRecord, IssueMessageRecord, IssueRecord
from backend.app.database.session import SessionLocal, init_db
from backend.app.graph.workflow import issue_graph
from backend.app.knowledge.service import knowledge_service


def _enrich_with_knowledge(state: dict) -> dict:
    knowledge_context, similar_issues = knowledge_service.retrieve_issue_context(state)
    return {**state, "knowledge_context": knowledge_context, "similar_issues": similar_issues}


def _persist_state(state: dict, *, created_by: str | None = None) -> None:
    """Persist the latest graph snapshot and append new messages/events."""
    init_db()
    issue_id = state["issue_id"]
    now = datetime.now(timezone.utc)
    created_at = datetime.fromisoformat(state["created_at"])

    with SessionLocal() as session:
        record = session.get(IssueRecord, issue_id)
        if record is None:
            record = IssueRecord(
                issue_id=issue_id, description=state["description"], status=state["status"],
                created_at=created_at, updated_at=now, state_snapshot=state, created_by=created_by,
            )
            session.add(record)
            session.flush()
            existing_message_count = 0
            existing_event_count = 0
        else:
            existing_message_count = session.scalar(
                select(func.count(IssueMessageRecord.id)).where(IssueMessageRecord.issue_id == issue_id)
            ) or 0
            existing_event_count = session.scalar(
                select(func.count(IssueEventRecord.id)).where(IssueEventRecord.issue_id == issue_id)
            ) or 0
            record.description = state["description"]
            record.status = state["status"]
            record.updated_at = now
            record.state_snapshot = state

        for sequence, item in enumerate(state.get("messages", [])[existing_message_count:], start=existing_message_count):
            session.add(IssueMessageRecord(
                issue_id=issue_id, sequence=sequence, role=item["role"], content=item["content"], created_at=now
            ))
        for sequence, item in enumerate(state.get("timeline", [])[existing_event_count:], start=existing_event_count):
            session.add(IssueEventRecord(
                issue_id=issue_id, sequence=sequence, event_type=item["event_type"],
                timestamp=datetime.fromisoformat(item["timestamp"]), message=item["message"],
            ))
        session.commit()
    knowledge_service.upsert_issue(state)


def create_issue(description: str, *, created_by: str | None = None) -> dict:
    """Create an issue, retrieve relevant knowledge, and start its workflow."""
    now = datetime.now(timezone.utc).isoformat()
    issue_id = str(uuid4())
    initial_state = {
        "issue_id": issue_id, "description": description, "status": "new", "created_at": now,
        "messages": [{"role": "user", "content": description}],
        "timeline": [{"event_type": "issue_created", "timestamp": now, "message": "Issue received from requester."}],
        "requirements": {}, "missing_information": [], "next_question": None, "next_question_field": None,
        "is_complete": False, "analysis_summary": "", "analysis_confidence": 0.0,
        "similar_issues": [], "knowledge_context": [], "classification": None, "investigation_report": None,
    }
    result = issue_graph.invoke(_enrich_with_knowledge(initial_state))
    _persist_state(result, created_by=created_by)
    return result


def get_issue(issue_id: str, *, created_by: str | None = None) -> dict | None:
    """Read the latest durable issue snapshot from the database."""
    init_db()
    with SessionLocal() as session:
        record = session.get(IssueRecord, issue_id)
        if record is None or (created_by is not None and record.created_by != created_by):
            return None
        return record.state_snapshot


def list_issues(*, limit: int = 50, offset: int = 0, created_by: str | None = None) -> dict:
    """Return a paginated issue summary, newest-updated first."""
    init_db()
    with SessionLocal() as session:
        query = select(IssueRecord)
        count_query = select(func.count()).select_from(IssueRecord)
        if created_by is not None:
            query = query.where(IssueRecord.created_by == created_by)
            count_query = count_query.where(IssueRecord.created_by == created_by)
        total = session.scalar(count_query) or 0
        records = session.scalars(
            query.order_by(IssueRecord.updated_at.desc()).offset(offset).limit(limit)
        ).all()
        items = []
        for record in records:
            snapshot = record.state_snapshot or {}
            classification = snapshot.get("classification")
            items.append({
                "issue_id": record.issue_id,
                "description": record.description,
                "status": record.status,
                "created_at": record.created_at.isoformat(),
                "updated_at": record.updated_at.isoformat(),
                "is_complete": bool(snapshot.get("is_complete", False)),
                "analysis_confidence": float(snapshot.get("analysis_confidence") or 0.0),
                "classification": ({
                    "category": classification.get("category"),
                    "confidence": classification.get("confidence", 0.0),
                    "needs_human_review": classification.get("needs_human_review", False),
                } if classification else None),
            })
    return {"items": items, "total": int(total), "limit": limit, "offset": offset}


def add_issue_message(issue_id: str, message: str, *, created_by: str | None = None) -> dict | None:
    """Append a user message and resume from the persisted issue snapshot."""
    state = get_issue(issue_id, created_by=created_by)
    if state is None:
        return None
    updated_state = {
        **state,
        "messages": [*state.get("messages", []), {"role": "user", "content": message}],
    }
    result = issue_graph.invoke(_enrich_with_knowledge(updated_state))
    _persist_state(result)
    return result
