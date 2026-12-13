from pydantic import BaseModel, Field


class BugInvestigationReport(BaseModel):
    status: str
    root_cause: str
    evidence: list[str] = Field(default_factory=list)
    api_observation: dict = Field(default_factory=dict)
    database_observation: dict = Field(default_factory=dict)
    log_observation: dict = Field(default_factory=dict)
    source_path: str | None = None
    proposed_patch: dict | None = None
    test_result: dict | None = None
    recovery_attempted: bool = False
    recovery_succeeded: bool = False
    recovery_notes: list[str] = Field(default_factory=list)
    requires_human_review: bool = True
    limitations: list[str] = Field(default_factory=list)
