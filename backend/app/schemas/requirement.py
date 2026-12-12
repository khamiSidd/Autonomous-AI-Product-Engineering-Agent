from pydantic import BaseModel, Field, model_validator


class RequirementProfile(BaseModel):
    """Facts gathered from the requester; unknown facts remain empty."""

    affected_area: str | None = None
    current_behavior: str | None = None
    expected_behavior: str | None = None
    desired_outcome: str | None = None
    affected_users: str | None = None
    business_impact: str | None = None
    time_context: str | None = None
    reproduction_steps: str | None = None
    constraints: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class RequirementAnalysis(BaseModel):
    """Structured result returned by the requirement analyzer."""

    profile: RequirementProfile
    missing_information: list[str] = Field(default_factory=list)
    next_question: str | None = None
    next_question_field: str | None = None
    is_complete: bool
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_question_state(self):
        if not self.is_complete and not self.next_question:
            raise ValueError("An incomplete requirement analysis must include a follow-up question.")
        if self.is_complete and self.next_question:
            raise ValueError("A complete requirement analysis must not include a follow-up question.")
        return self
