from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.schemas.issue import IssueCreate, IssueMessageCreate, IssueResponse
from backend.app.services.issue_service import add_issue_message, create_issue, get_issue, list_issues
from backend.app.database.models import UserRecord
from backend.app.security.auth import get_current_user

router = APIRouter(prefix="/issues", tags=["issues"])


@router.get("")
def read_issues(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: UserRecord = Depends(get_current_user),
) -> dict:
    """Return a paginated list of persisted issues for the application dashboard."""
    owner = user.user_id if user.role == "requester" else None
    return list_issues(limit=limit, offset=offset, created_by=owner)


@router.post("", response_model=IssueResponse, status_code=status.HTTP_201_CREATED)
def submit_issue(payload: IssueCreate, user: UserRecord = Depends(get_current_user)) -> IssueResponse:
    """Create an issue and begin contextual requirement gathering."""
    return IssueResponse.model_validate(create_issue(payload.description, created_by=user.user_id))


@router.get("/{issue_id}", response_model=IssueResponse)
def read_issue(issue_id: str, user: UserRecord = Depends(get_current_user)) -> IssueResponse:
    """Return the latest state and conversation for an issue."""
    result = get_issue(issue_id, created_by=user.user_id if user.role == "requester" else None)
    if result is None:
        raise HTTPException(status_code=404, detail="Issue not found.")
    return IssueResponse.model_validate(result)


@router.post("/{issue_id}/messages", response_model=IssueResponse)
def add_message(issue_id: str, payload: IssueMessageCreate, user: UserRecord = Depends(get_current_user)) -> IssueResponse:
    """Add a user response and resume requirement gathering."""
    result = add_issue_message(issue_id, payload.message, created_by=user.user_id if user.role == "requester" else None)
    if result is None:
        raise HTTPException(status_code=404, detail="Issue not found.")
    return IssueResponse.model_validate(result)
