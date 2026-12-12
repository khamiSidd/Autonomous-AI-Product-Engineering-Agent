from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, select

from backend.app.agents.product_plan_agent import build_product_plan_generator
from backend.app.database.models import (
    EngineeringTicketRecord,
    IssueEventRecord,
    IssueRecord,
    ProductBlockerRecord,
    ProductConflictRecord,
    ProductDecisionRecord,
    ProductFollowUpRecord,
    ProductRequirementRecord,
)
from backend.app.database.session import SessionLocal, init_db
from backend.app.knowledge.service import knowledge_service


class ProductWorkflowError(Exception):
    pass


class ProductNotFoundError(ProductWorkflowError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _append_event(session, issue_id: str, event_type: str, message: str) -> None:
    now = _now()
    sequence = session.scalar(
        select(func.count(IssueEventRecord.id)).where(IssueEventRecord.issue_id == issue_id)
    ) or 0
    session.add(
        IssueEventRecord(
            issue_id=issue_id,
            sequence=sequence,
            event_type=event_type,
            timestamp=now,
            message=message,
        )
    )

    # Keep the issue snapshot timeline aligned with the append-only event table.
    # IssueService uses the timeline length to determine which events are new.
    issue = session.get(IssueRecord, issue_id)
    if issue is not None:
        snapshot = dict(issue.state_snapshot or {})
        timeline = list(snapshot.get("timeline", []))
        timeline.append({
            "event_type": event_type,
            "timestamp": now.isoformat(),
            "message": message,
        })
        snapshot["timeline"] = timeline
        issue.state_snapshot = snapshot
        issue.updated_at = now


def _ticket_dict(ticket: EngineeringTicketRecord) -> dict:
    return {
        "ticket_id": ticket.ticket_id,
        "issue_id": ticket.issue_id,
        "prd_id": ticket.prd_id,
        "sequence": ticket.sequence,
        "ticket_type": ticket.ticket_type,
        "title": ticket.title,
        "description": ticket.description,
        "priority": ticket.priority,
        "acceptance_criteria": ticket.acceptance_criteria,
        "dependencies": ticket.dependencies,
        "owner": ticket.owner,
        "status": ticket.status,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
    }


def _conflict_dict(conflict: ProductConflictRecord) -> dict:
    return {
        "conflict_id": conflict.conflict_id,
        "prd_id": conflict.prd_id,
        "title": conflict.title,
        "description": conflict.description,
        "source_ids": conflict.source_ids,
        "status": conflict.status,
        "resolution": conflict.resolution,
        "resolved_by": conflict.resolved_by,
        "created_at": conflict.created_at,
        "resolved_at": conflict.resolved_at,
    }


def _plan_dict(session, prd: ProductRequirementRecord) -> dict:
    tickets = session.scalars(
        select(EngineeringTicketRecord)
        .where(EngineeringTicketRecord.prd_id == prd.prd_id)
        .order_by(EngineeringTicketRecord.sequence)
    ).all()
    conflicts = session.scalars(
        select(ProductConflictRecord)
        .where(ProductConflictRecord.prd_id == prd.prd_id)
        .order_by(ProductConflictRecord.created_at)
    ).all()
    return {
        "prd_id": prd.prd_id,
        "issue_id": prd.issue_id,
        "version": prd.version,
        "title": prd.title,
        "problem_statement": prd.problem_statement,
        "goals": prd.goals,
        "non_goals": prd.non_goals,
        "user_stories": prd.user_stories,
        "functional_requirements": prd.functional_requirements,
        "acceptance_criteria": prd.acceptance_criteria,
        "risks": prd.risks,
        "source_snapshot": prd.source_snapshot,
        "status": prd.status,
        "created_at": prd.created_at,
        "created_by": prd.created_by,
        "tickets": [_ticket_dict(ticket) for ticket in tickets],
        "conflicts": [_conflict_dict(conflict) for conflict in conflicts],
    }


def _validate_ticket_issue(session, issue_id: str, ticket_id: str | None):
    if not ticket_id:
        return None
    ticket = session.get(EngineeringTicketRecord, ticket_id)
    if ticket is None or ticket.issue_id != issue_id:
        raise ProductNotFoundError("Engineering ticket not found for this issue.")
    return ticket


def validate_closure(session, issue_id: str) -> dict:
    issue = session.get(IssueRecord, issue_id)
    if issue is None:
        raise ProductNotFoundError("Issue not found.")

    plans = session.scalars(
        select(ProductRequirementRecord)
        .where(ProductRequirementRecord.issue_id == issue_id)
        .order_by(ProductRequirementRecord.version.desc())
    ).all()
    latest = plans[0] if plans else None
    missing = []

    if latest is None:
        missing.append("A product requirements document has not been created.")
    else:
        if latest.status != "approved":
            missing.append("The latest PRD must be approved by a stakeholder.")
        open_conflicts = session.scalar(
            select(func.count(ProductConflictRecord.conflict_id)).where(
                ProductConflictRecord.prd_id == latest.prd_id,
                ProductConflictRecord.status == "open",
            )
        ) or 0
        if open_conflicts:
            missing.append(f"{open_conflicts} requirement conflict(s) remain unresolved.")

        tickets = session.scalars(
            select(EngineeringTicketRecord).where(
                EngineeringTicketRecord.prd_id == latest.prd_id
            )
        ).all()
        if not tickets:
            missing.append("The approved PRD has no engineering tickets.")
        elif any(ticket.status != "done" for ticket in tickets):
            missing.append("All engineering tickets linked to the latest PRD must be done.")

    open_blockers = session.scalar(
        select(func.count(ProductBlockerRecord.blocker_id)).where(
            ProductBlockerRecord.issue_id == issue_id,
            ProductBlockerRecord.status == "open",
        )
    ) or 0
    pending_followups = session.scalar(
        select(func.count(ProductFollowUpRecord.follow_up_id)).where(
            ProductFollowUpRecord.issue_id == issue_id,
            ProductFollowUpRecord.status == "pending",
        )
    ) or 0
    if open_blockers:
        missing.append(f"{open_blockers} blocker(s) remain open.")
    if pending_followups:
        missing.append(f"{pending_followups} follow-up(s) remain pending.")

    return {
        "eligible": not missing,
        "missing_requirements": missing,
        "latest_prd_id": latest.prd_id if latest else None,
        "latest_prd_version": latest.version if latest else None,
        "open_blockers": open_blockers,
        "pending_follow_ups": pending_followups,
    }


class ProductManagementService:
    def __init__(self, generator=None) -> None:
        self.generator = generator or build_product_plan_generator()

    def create_plan(self, issue_id: str, created_by: str | None = None) -> dict:
        init_db()
        with SessionLocal() as session:
            issue = session.get(IssueRecord, issue_id)
            if issue is None:
                raise ProductNotFoundError("Issue not found.")
            state = issue.state_snapshot or {}
            if not state.get("is_complete"):
                raise ProductWorkflowError(
                    "Requirement gathering must be complete before a PRD can be generated."
                )
            classification = state.get("classification") or {}
            if classification.get("category") == "duplicate":
                raise ProductWorkflowError(
                    "A duplicate issue should be linked to its existing issue, not planned as new work."
                )

        query = " ".join([
            state.get("description", ""),
            str(state.get("requirements", {})),
            str((state.get("classification") or {}).get("category", "")),
        ])
        knowledge = knowledge_service.search(query, limit=10)
        draft = self.generator.generate(state, knowledge)
        now = _now()

        source_snapshot = {
            "issue_id": issue_id,
            "description": state.get("description"),
            "requirements": state.get("requirements", {}),
            "classification": classification,
            "knowledge_sources": [
                {
                    "knowledge_id": item.get("knowledge_id"),
                    "title": item.get("title"),
                    "source_id": item.get("source_id"),
                    "source_type": item.get("source_type"),
                    "version": item.get("version"),
                    "is_stale": item.get("is_stale"),
                    "possible_conflict": item.get("possible_conflict"),
                }
                for item in knowledge
            ],
            "generated_at": now.isoformat(),
        }

        with SessionLocal() as session:
            issue = session.get(IssueRecord, issue_id)
            if issue is None:
                raise ProductNotFoundError("Issue not found.")
            latest_version = session.scalar(
                select(func.max(ProductRequirementRecord.version)).where(
                    ProductRequirementRecord.issue_id == issue_id
                )
            ) or 0
            version = latest_version + 1

            unresolved_sources = [
                item for item in knowledge if item.get("possible_conflict")
            ]
            prd = ProductRequirementRecord(
                prd_id=str(uuid4()),
                issue_id=issue_id,
                version=version,
                title=draft.title,
                problem_statement=draft.problem_statement,
                goals=draft.goals,
                non_goals=draft.non_goals,
                user_stories=draft.user_stories,
                functional_requirements=draft.functional_requirements,
                acceptance_criteria=draft.acceptance_criteria,
                risks=draft.risks,
                source_snapshot=source_snapshot,
                status="needs_conflict_review" if unresolved_sources else "draft",
                created_at=now,
                created_by=created_by,
            )
            session.add(prd)
            session.flush()

            for item in unresolved_sources:
                session.add(
                    ProductConflictRecord(
                        conflict_id=str(uuid4()),
                        prd_id=prd.prd_id,
                        title="Retrieved organisational sources may conflict",
                        description=(
                            "The knowledge retrieval layer flagged this source as possibly "
                            "conflicting. A stakeholder must inspect the source material and "
                            "record an explicit resolution before PRD approval."
                        ),
                        source_ids=[
                            item.get("knowledge_id"),
                            item.get("source_id"),
                        ],
                        status="open",
                        created_at=now,
                    )
                )

            for index, ticket in enumerate(draft.tickets, start=1):
                dependencies = [
                    dependency
                    for dependency in ticket.dependencies
                    if 1 <= dependency <= len(draft.tickets) and dependency != index
                ]
                session.add(
                    EngineeringTicketRecord(
                        ticket_id=str(uuid4()),
                        issue_id=issue_id,
                        prd_id=prd.prd_id,
                        sequence=index,
                        ticket_type=ticket.ticket_type,
                        title=ticket.title,
                        description=ticket.description,
                        priority=ticket.priority,
                        acceptance_criteria=ticket.acceptance_criteria,
                        dependencies=dependencies,
                        owner=None,
                        status="open",
                        created_at=now,
                        updated_at=now,
                    )
                )

            if latest_version:
                previous = session.scalar(
                    select(ProductRequirementRecord).where(
                        ProductRequirementRecord.issue_id == issue_id,
                        ProductRequirementRecord.version == latest_version,
                    )
                )
                if previous and previous.status not in {"approved", "rejected"}:
                    previous.status = "superseded"

            _append_event(
                session,
                issue_id,
                "product_plan_generated",
                f"Draft PRD v{version} and {len(draft.tickets)} engineering ticket(s) generated.",
            )
            session.commit()
            session.refresh(prd)
            return _plan_dict(session, prd)

    def list_plans(self, issue_id: str) -> list[dict]:
        init_db()
        with SessionLocal() as session:
            if session.get(IssueRecord, issue_id) is None:
                raise ProductNotFoundError("Issue not found.")
            plans = session.scalars(
                select(ProductRequirementRecord)
                .where(ProductRequirementRecord.issue_id == issue_id)
                .order_by(ProductRequirementRecord.version.desc())
            ).all()
            return [_plan_dict(session, plan) for plan in plans]

    def decide(self, prd_id: str, *, decision: str, stakeholder: str, comment: str) -> dict:
        init_db()
        with SessionLocal() as session:
            prd = session.get(ProductRequirementRecord, prd_id)
            if prd is None:
                raise ProductNotFoundError("PRD not found.")
            if prd.status == "superseded":
                raise ProductWorkflowError("A superseded PRD cannot receive a new decision.")
            if decision == "approved":
                open_conflicts = session.scalar(
                    select(func.count(ProductConflictRecord.conflict_id)).where(
                        ProductConflictRecord.prd_id == prd_id,
                        ProductConflictRecord.status == "open",
                    )
                ) or 0
                if open_conflicts:
                    raise ProductWorkflowError(
                        "Resolve all recorded requirement conflicts before approving this PRD."
                    )

            prd.status = {
                "approved": "approved",
                "rejected": "rejected",
                "request_changes": "needs_changes",
            }[decision]
            record = ProductDecisionRecord(
                decision_id=str(uuid4()),
                issue_id=prd.issue_id,
                prd_id=prd_id,
                decision=decision,
                stakeholder=stakeholder,
                comment=comment,
                created_at=_now(),
            )
            session.add(record)
            _append_event(
                session,
                prd.issue_id,
                "stakeholder_decision_recorded",
                f"Stakeholder {stakeholder} recorded '{decision}' for PRD v{prd.version}.",
            )
            session.commit()
            session.refresh(record)
            return {
                "decision_id": record.decision_id,
                "prd_id": record.prd_id,
                "decision": record.decision,
                "stakeholder": record.stakeholder,
                "comment": record.comment,
                "created_at": record.created_at,
            }

    def add_conflict(
        self, prd_id: str, *, title: str, description: str, source_ids: list[str]
    ) -> dict:
        init_db()
        with SessionLocal() as session:
            prd = session.get(ProductRequirementRecord, prd_id)
            if prd is None:
                raise ProductNotFoundError("PRD not found.")
            if prd.status in {"approved", "rejected", "superseded"}:
                raise ProductWorkflowError("Conflicts cannot be added to a finalised PRD.")
            conflict = ProductConflictRecord(
                conflict_id=str(uuid4()),
                prd_id=prd_id,
                title=title,
                description=description,
                source_ids=source_ids,
                status="open",
                created_at=_now(),
            )
            session.add(conflict)
            prd.status = "needs_conflict_review"
            _append_event(
                session,
                prd.issue_id,
                "requirement_conflict_opened",
                f"Requirement conflict recorded for PRD v{prd.version}: {title}",
            )
            session.commit()
            session.refresh(conflict)
            return _conflict_dict(conflict)

    def resolve_conflict(
        self, conflict_id: str, *, resolution: str, resolved_by: str
    ) -> dict:
        init_db()
        with SessionLocal() as session:
            conflict = session.get(ProductConflictRecord, conflict_id)
            if conflict is None:
                raise ProductNotFoundError("Requirement conflict not found.")
            if conflict.status != "open":
                raise ProductWorkflowError("This conflict is already closed.")
            conflict.status = "resolved"
            conflict.resolution = resolution
            conflict.resolved_by = resolved_by
            conflict.resolved_at = _now()
            prd = session.get(ProductRequirementRecord, conflict.prd_id)
            remaining = session.scalar(
                select(func.count(ProductConflictRecord.conflict_id)).where(
                    ProductConflictRecord.prd_id == conflict.prd_id,
                    ProductConflictRecord.status == "open",
                )
            ) or 0
            if prd and remaining == 0 and prd.status == "needs_conflict_review":
                prd.status = "draft"
            if prd:
                _append_event(
                    session,
                    prd.issue_id,
                    "requirement_conflict_resolved",
                    f"Conflict '{conflict.title}' resolved by {resolved_by}.",
                )
            session.commit()
            session.refresh(conflict)
            return _conflict_dict(conflict)

    def update_ticket(self, ticket_id: str, changes: dict) -> dict:
        init_db()
        with SessionLocal() as session:
            ticket = session.get(EngineeringTicketRecord, ticket_id)
            if ticket is None:
                raise ProductNotFoundError("Engineering ticket not found.")
            for key, value in changes.items():
                if value is not None:
                    setattr(ticket, key, value)
            ticket.updated_at = _now()
            _append_event(
                session,
                ticket.issue_id,
                "engineering_ticket_updated",
                f"Ticket '{ticket.title}' updated: {changes}.",
            )
            session.commit()
            session.refresh(ticket)
            return _ticket_dict(ticket)

    def create_blocker(
        self, issue_id: str, data: dict
    ) -> dict:
        init_db()
        with SessionLocal() as session:
            if session.get(IssueRecord, issue_id) is None:
                raise ProductNotFoundError("Issue not found.")
            ticket = _validate_ticket_issue(session, issue_id, data.get("ticket_id"))
            now = _now()
            blocker = ProductBlockerRecord(
                blocker_id=str(uuid4()),
                issue_id=issue_id,
                ticket_id=data.get("ticket_id"),
                title=data["title"],
                description=data["description"],
                blocker_type=data["blocker_type"],
                owner=data.get("owner"),
                status="open",
                due_at=data.get("due_at"),
                created_at=now,
                updated_at=now,
            )
            session.add(blocker)
            if ticket and ticket.status != "done":
                ticket.status = "blocked"
                ticket.updated_at = now
            _append_event(
                session,
                issue_id,
                "blocker_created",
                f"Blocker opened: {blocker.title}.",
            )
            session.commit()
            session.refresh(blocker)
            return self._blocker_dict(blocker)

    @staticmethod
    def _blocker_dict(blocker: ProductBlockerRecord) -> dict:
        return {
            "blocker_id": blocker.blocker_id,
            "issue_id": blocker.issue_id,
            "ticket_id": blocker.ticket_id,
            "title": blocker.title,
            "description": blocker.description,
            "blocker_type": blocker.blocker_type,
            "owner": blocker.owner,
            "status": blocker.status,
            "resolution": blocker.resolution,
            "due_at": blocker.due_at,
            "created_at": blocker.created_at,
            "updated_at": blocker.updated_at,
            "resolved_at": blocker.resolved_at,
        }

    def update_blocker(self, blocker_id: str, data: dict) -> dict:
        init_db()
        with SessionLocal() as session:
            blocker = session.get(ProductBlockerRecord, blocker_id)
            if blocker is None:
                raise ProductNotFoundError("Blocker not found.")
            if data.get("owner") is not None:
                blocker.owner = data["owner"]
            status = data["status"]
            blocker.status = status
            if status == "resolved":
                if not data.get("resolution"):
                    raise ProductWorkflowError("A resolution note is required to resolve a blocker.")
                blocker.resolution = data["resolution"]
                blocker.resolved_at = _now()
            blocker.updated_at = _now()

            if blocker.ticket_id and status in {"resolved", "cancelled"}:
                ticket = session.get(EngineeringTicketRecord, blocker.ticket_id)
                remaining = session.scalar(
                    select(func.count(ProductBlockerRecord.blocker_id)).where(
                        ProductBlockerRecord.ticket_id == blocker.ticket_id,
                        ProductBlockerRecord.status == "open",
                        ProductBlockerRecord.blocker_id != blocker_id,
                    )
                ) or 0
                if ticket and ticket.status == "blocked" and remaining == 0:
                    ticket.status = "in_progress"
                    ticket.updated_at = _now()

            _append_event(
                session,
                blocker.issue_id,
                "blocker_updated",
                f"Blocker '{blocker.title}' status changed to {status}.",
            )
            session.commit()
            session.refresh(blocker)
            return self._blocker_dict(blocker)

    def create_follow_up(self, issue_id: str, data: dict) -> dict:
        init_db()
        with SessionLocal() as session:
            if session.get(IssueRecord, issue_id) is None:
                raise ProductNotFoundError("Issue not found.")
            _validate_ticket_issue(session, issue_id, data.get("ticket_id"))
            follow_up = ProductFollowUpRecord(
                follow_up_id=str(uuid4()),
                issue_id=issue_id,
                ticket_id=data.get("ticket_id"),
                owner=data["owner"],
                message=data["message"],
                due_at=data.get("due_at"),
                status="pending",
                created_at=_now(),
            )
            session.add(follow_up)
            _append_event(
                session,
                issue_id,
                "follow_up_created",
                f"Follow-up assigned to {follow_up.owner}: {follow_up.message}",
            )
            session.commit()
            session.refresh(follow_up)
            return self._follow_up_dict(follow_up)

    @staticmethod
    def _follow_up_dict(item: ProductFollowUpRecord) -> dict:
        return {
            "follow_up_id": item.follow_up_id,
            "issue_id": item.issue_id,
            "ticket_id": item.ticket_id,
            "owner": item.owner,
            "message": item.message,
            "due_at": item.due_at,
            "status": item.status,
            "created_at": item.created_at,
            "completed_at": item.completed_at,
        }

    def complete_follow_up(self, follow_up_id: str) -> dict:
        init_db()
        with SessionLocal() as session:
            item = session.get(ProductFollowUpRecord, follow_up_id)
            if item is None:
                raise ProductNotFoundError("Follow-up not found.")
            if item.status != "pending":
                raise ProductWorkflowError("This follow-up is not pending.")
            item.status = "completed"
            item.completed_at = _now()
            _append_event(
                session,
                item.issue_id,
                "follow_up_completed",
                f"Follow-up completed by {item.owner}: {item.message}",
            )
            session.commit()
            session.refresh(item)
            return self._follow_up_dict(item)

    def summary(self, issue_id: str) -> dict:
        init_db()
        with SessionLocal() as session:
            if session.get(IssueRecord, issue_id) is None:
                raise ProductNotFoundError("Issue not found.")
            plans = session.scalars(
                select(ProductRequirementRecord)
                .where(ProductRequirementRecord.issue_id == issue_id)
                .order_by(ProductRequirementRecord.version.desc())
            ).all()
            tickets = session.scalars(
                select(EngineeringTicketRecord)
                .where(EngineeringTicketRecord.issue_id == issue_id)
                .order_by(EngineeringTicketRecord.prd_id, EngineeringTicketRecord.sequence)
            ).all()
            blockers = session.scalars(
                select(ProductBlockerRecord)
                .where(ProductBlockerRecord.issue_id == issue_id)
                .order_by(ProductBlockerRecord.created_at.desc())
            ).all()
            followups = session.scalars(
                select(ProductFollowUpRecord)
                .where(ProductFollowUpRecord.issue_id == issue_id)
                .order_by(ProductFollowUpRecord.created_at.desc())
            ).all()
            return {
                "issue_id": issue_id,
                "plans": [_plan_dict(session, plan) for plan in plans],
                "tickets": [_ticket_dict(ticket) for ticket in tickets],
                "blockers": [self._blocker_dict(item) for item in blockers],
                "follow_ups": [self._follow_up_dict(item) for item in followups],
                "closure_validation": validate_closure(session, issue_id),
            }

    def close_issue(self, issue_id: str) -> dict:
        init_db()
        with SessionLocal() as session:
            issue = session.get(IssueRecord, issue_id)
            if issue is None:
                raise ProductNotFoundError("Issue not found.")
            validation = validate_closure(session, issue_id)
            if not validation["eligible"]:
                raise ProductWorkflowError(
                    "Issue cannot be closed: " + " ".join(validation["missing_requirements"])
                )
            issue.status = "closed"
            snapshot = dict(issue.state_snapshot or {})
            snapshot["status"] = "closed"
            issue.state_snapshot = snapshot
            issue.updated_at = _now()
            _append_event(
                session,
                issue_id,
                "issue_closed",
                "Issue closure validation passed: approved PRD, completed tickets, no open blockers, no pending follow-ups.",
            )
            session.commit()
            return {
                "issue_id": issue_id,
                "status": "closed",
                "closure_validation": validation,
            }


product_management_service = ProductManagementService()
