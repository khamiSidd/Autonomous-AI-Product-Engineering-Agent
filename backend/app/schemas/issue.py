from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class IssueCreate(BaseModel):
    """Payload submitted when a user reports an issue."""

    description: str = Field(min_length=10, max_length=5000)

    model_config = ConfigDict(str_strip_whitespace=True)


class IssueEvent(BaseModel):
    event_type: str
    timestamp: datetime
    message: str


class IssueResponse(BaseModel):
    issue_id: UUID
    description: str
    status: str
    created_at: datetime
    timeline: list[IssueEvent]
