from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.classification import IssueClassification
from backend.app.schemas.investigation import BugInvestigationReport
from backend.app.schemas.knowledge import KnowledgeResult
from backend.app.schemas.requirement import RequirementProfile


class IssueCreate(BaseModel):
    """Payload submitted when a user reports an issue."""

    description: str = Field(min_length=10, max_length=5000)

    model_config = ConfigDict(str_strip_whitespace=True)


class IssueMessageCreate(BaseModel):
    """A follow-up message in an existing issue conversation."""

    message: str = Field(min_length=1, max_length=5000)

    model_config = ConfigDict(str_strip_whitespace=True)


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class IssueEvent(BaseModel):
    event_type: str
    timestamp: datetime
    message: str


class IssueResponse(BaseModel):
    issue_id: UUID
    description: str
    status: str
    created_at: datetime
    messages: list[ConversationMessage]
    requirements: RequirementProfile
    missing_information: list[str]
    next_question: str | None
    next_question_field: str | None
    is_complete: bool
    analysis_summary: str
    analysis_confidence: float
    classification: IssueClassification | None = None
    investigation_report: BugInvestigationReport | None = None
    knowledge_context: list[KnowledgeResult] = Field(default_factory=list)
    timeline: list[IssueEvent]
