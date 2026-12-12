from fastapi import APIRouter, status

from backend.app.schemas.issue import IssueCreate, IssueResponse
from backend.app.services.issue_service import create_issue

router = APIRouter(prefix="/issues", tags=["issues"])


@router.post("", response_model=IssueResponse, status_code=status.HTTP_201_CREATED)
def submit_issue(payload: IssueCreate) -> IssueResponse:
    """Accept an issue and execute the initial intake graph."""

    result = create_issue(payload.description)
    return IssueResponse.model_validate(result)
