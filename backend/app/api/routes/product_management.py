from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.database.models import UserRecord
from backend.app.security.auth import require_roles
from backend.app.schemas.product import (
    BlockerCreate,
    BlockerUpdate,
    EngineeringTicketUpdate,
    FollowUpCreate,
    ProductConflictCreate,
    ProductConflictResolve,
    ProductDecisionCreate,
    ProductManagementSummary,
    ProductPlanCreate,
    ProductPlanResponse,
)
from backend.app.services.product_management_service import (
    ProductManagementService,
    ProductNotFoundError,
    ProductWorkflowError,
)

router = APIRouter(prefix="/product", tags=["product management"])
service = ProductManagementService()


def _raise_http_error(exc: ProductWorkflowError) -> None:
    if isinstance(exc, ProductNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post(
    "/issues/{issue_id}/plans",
    response_model=ProductPlanResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_product_plan(issue_id: str, payload: ProductPlanCreate, _: UserRecord = Depends(require_roles("product_manager"))) -> dict:
    """Generate a versioned draft PRD and a linked set of engineering tickets."""

    try:
        return service.create_plan(issue_id, created_by=payload.created_by)
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.get(
    "/issues/{issue_id}/plans",
    response_model=list[ProductPlanResponse],
)
def list_product_plans(issue_id: str, _: UserRecord = Depends(require_roles("product_manager", "engineer", "stakeholder"))) -> list[dict]:
    """List all PRD versions for an issue, newest first."""

    try:
        return service.list_plans(issue_id)
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.post("/plans/{prd_id}/decisions", status_code=status.HTTP_201_CREATED)
def record_stakeholder_decision(prd_id: str, payload: ProductDecisionCreate, _: UserRecord = Depends(require_roles("stakeholder"))) -> dict:
    """Record an explicit stakeholder decision; the generator cannot approve a PRD."""

    try:
        return service.decide(
            prd_id,
            decision=payload.decision,
            stakeholder=payload.stakeholder,
            comment=payload.comment,
        )
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.post("/plans/{prd_id}/conflicts", status_code=status.HTTP_201_CREATED)
def record_requirement_conflict(prd_id: str, payload: ProductConflictCreate, _: UserRecord = Depends(require_roles("product_manager"))) -> dict:
    """Record a product/policy disagreement that must be resolved by a stakeholder."""

    try:
        return service.add_conflict(
            prd_id,
            title=payload.title,
            description=payload.description,
            source_ids=payload.source_ids,
        )
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.post("/conflicts/{conflict_id}/resolve")
def resolve_requirement_conflict(
    conflict_id: str,
    payload: ProductConflictResolve,
    _: UserRecord = Depends(require_roles("stakeholder")),
) -> dict:
    """Record the accountable stakeholder's explicit conflict resolution."""

    try:
        return service.resolve_conflict(
            conflict_id,
            resolution=payload.resolution,
            resolved_by=payload.resolved_by,
        )
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.patch("/tickets/{ticket_id}")
def update_engineering_ticket(
    ticket_id: str,
    payload: EngineeringTicketUpdate,
    _: UserRecord = Depends(require_roles("engineer")),
) -> dict:
    """Update a ticket's explicitly supplied owner, status, or priority."""

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Supply at least one ticket field to update.")
    try:
        return service.update_ticket(ticket_id, changes)
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.post("/issues/{issue_id}/blockers", status_code=status.HTTP_201_CREATED)
def create_blocker(issue_id: str, payload: BlockerCreate, _: UserRecord = Depends(require_roles("engineer", "product_manager"))) -> dict:
    """Record an owned blocker and mark its linked ticket blocked."""

    try:
        return service.create_blocker(issue_id, payload.model_dump())
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.patch("/blockers/{blocker_id}")
def update_blocker(blocker_id: str, payload: BlockerUpdate, _: UserRecord = Depends(require_roles("engineer", "product_manager"))) -> dict:
    """Resolve, cancel, or reassign an existing blocker."""

    try:
        return service.update_blocker(
            blocker_id,
            payload.model_dump(exclude_unset=True),
        )
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.post("/issues/{issue_id}/follow-ups", status_code=status.HTTP_201_CREATED)
def create_follow_up(issue_id: str, payload: FollowUpCreate, _: UserRecord = Depends(require_roles("product_manager", "stakeholder"))) -> dict:
    """Create a named follow-up with an optional due date and ticket link."""

    try:
        return service.create_follow_up(issue_id, payload.model_dump())
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.post("/follow-ups/{follow_up_id}/complete")
def complete_follow_up(follow_up_id: str, _: UserRecord = Depends(require_roles("engineer", "product_manager", "stakeholder"))) -> dict:
    """Mark a pending follow-up complete and append an audit event."""

    try:
        return service.complete_follow_up(follow_up_id)
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.get(
    "/issues/{issue_id}/management",
    response_model=ProductManagementSummary,
)
def get_product_management_summary(issue_id: str, _: UserRecord = Depends(require_roles("product_manager", "engineer", "stakeholder"))) -> dict:
    """Return PRD versions, tickets, blockers, follow-ups, and closure readiness."""

    try:
        return service.summary(issue_id)
    except ProductWorkflowError as exc:
        _raise_http_error(exc)


@router.post("/issues/{issue_id}/close")
def close_issue(issue_id: str, _: UserRecord = Depends(require_roles("stakeholder"))) -> dict:
    """Close an issue only after approval and all delivery work is complete."""

    try:
        return service.close_issue(issue_id)
    except ProductWorkflowError as exc:
        _raise_http_error(exc)
