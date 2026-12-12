from fastapi import APIRouter, HTTPException, status

from backend.app.schemas.issue import (
    IssueCreate,
    IssueMessageCreate,
    IssueResponse,
)
from backend.app.services.issue_service import (
    add_issue_message,
    create_issue,
    get_issue,
)

router = APIRouter(prefix="/issues", tags=["issues"])


@router.post("", response_model=IssueResponse, status_code=status.HTTP_201_CREATED)
def submit_issue(payload: IssueCreate) -> IssueResponse:
    """Create an issue and begin contextual requirement gathering."""

    result = create_issue(payload.description)
    return IssueResponse.model_validate(result)


@router.get("/{issue_id}", response_model=IssueResponse)
def read_issue(issue_id: str) -> IssueResponse:
    """Return the latest state and conversation for an issue."""

    result = get_issue(issue_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Issue not found.")
    return IssueResponse.model_validate(result)


@router.post("/{issue_id}/messages", response_model=IssueResponse)
def add_message(
    issue_id: str,
    payload: IssueMessageCreate,
) -> IssueResponse:
    """Add a user response and resume requirement gathering."""

    result = add_issue_message(issue_id, payload.message)
    if result is None:
        raise HTTPException(status_code=404, detail="Issue not found.")
    return IssueResponse.model_validate(result)
