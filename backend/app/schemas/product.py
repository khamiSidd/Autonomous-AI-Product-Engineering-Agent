from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


TicketType = Literal["backend", "frontend", "data", "testing", "operations", "research"]
TicketPriority = Literal["critical", "high", "medium", "low"]
TicketStatus = Literal["open", "in_progress", "blocked", "done"]
PrdStatus = Literal[
    "draft", "needs_conflict_review", "in_review", "approved", "rejected",
    "needs_changes", "superseded",
]


class TicketDraft(BaseModel):
    ticket_type: TicketType
    title: str = Field(min_length=5, max_length=500)
    description: str = Field(min_length=10, max_length=5000)
    priority: TicketPriority = "medium"
    acceptance_criteria: list[str] = Field(min_length=1)
    dependencies: list[int] = Field(default_factory=list)


class ProductPlanDraft(BaseModel):
    title: str = Field(min_length=5, max_length=500)
    problem_statement: str = Field(min_length=10, max_length=5000)
    goals: list[str] = Field(min_length=1)
    non_goals: list[str] = Field(default_factory=list)
    user_stories: list[str] = Field(min_length=1)
    functional_requirements: list[str] = Field(min_length=1)
    acceptance_criteria: list[str] = Field(min_length=1)
    risks: list[str] = Field(default_factory=list)
    tickets: list[TicketDraft] = Field(min_length=1)


class ProductPlanCreate(BaseModel):
    created_by: str | None = Field(default=None, min_length=2, max_length=200)

    model_config = ConfigDict(str_strip_whitespace=True)


class ProductDecisionCreate(BaseModel):
    decision: Literal["approved", "rejected", "request_changes"]
    stakeholder: str = Field(min_length=2, max_length=200)
    comment: str = Field(min_length=3, max_length=5000)

    model_config = ConfigDict(str_strip_whitespace=True)


class ProductConflictCreate(BaseModel):
    title: str = Field(min_length=5, max_length=500)
    description: str = Field(min_length=10, max_length=5000)
    source_ids: list[str] = Field(default_factory=list)


class ProductConflictResolve(BaseModel):
    resolution: str = Field(min_length=10, max_length=5000)
    resolved_by: str = Field(min_length=2, max_length=200)

    model_config = ConfigDict(str_strip_whitespace=True)


class EngineeringTicketUpdate(BaseModel):
    status: TicketStatus | None = None
    owner: str | None = Field(default=None, max_length=200)
    priority: TicketPriority | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class BlockerCreate(BaseModel):
    ticket_id: str | None = None
    title: str = Field(min_length=5, max_length=500)
    description: str = Field(min_length=10, max_length=5000)
    blocker_type: Literal["dependency", "technical", "resource", "decision", "external"]
    owner: str | None = Field(default=None, max_length=200)
    due_at: datetime | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class BlockerUpdate(BaseModel):
    status: Literal["open", "resolved", "cancelled"]
    resolution: str | None = Field(default=None, max_length=5000)
    owner: str | None = Field(default=None, max_length=200)

    model_config = ConfigDict(str_strip_whitespace=True)


class FollowUpCreate(BaseModel):
    ticket_id: str | None = None
    owner: str = Field(min_length=2, max_length=200)
    message: str = Field(min_length=5, max_length=5000)
    due_at: datetime | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class ProductPlanResponse(BaseModel):
    prd_id: str
    issue_id: str
    version: int
    title: str
    problem_statement: str
    goals: list[str]
    non_goals: list[str]
    user_stories: list[str]
    functional_requirements: list[str]
    acceptance_criteria: list[str]
    risks: list[str]
    source_snapshot: dict
    status: PrdStatus
    created_at: datetime
    created_by: str | None
    tickets: list[dict] = Field(default_factory=list)
    conflicts: list[dict] = Field(default_factory=list)


class ProductDecisionResponse(BaseModel):
    decision_id: str
    prd_id: str
    decision: str
    stakeholder: str
    comment: str
    created_at: datetime


class ProductManagementSummary(BaseModel):
    issue_id: str
    plans: list[dict]
    tickets: list[dict]
    blockers: list[dict]
    follow_ups: list[dict]
    closure_validation: dict
