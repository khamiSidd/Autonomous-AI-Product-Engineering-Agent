from typing import Literal

from pydantic import BaseModel, Field, model_validator


ClassificationCategory = Literal[
    "bug",
    "new_feature",
    "enhancement",
    "configuration_operational",
    "duplicate",
]


class IssueClassification(BaseModel):
    """Evidence-backed classification produced after requirement gathering."""

    category: ClassificationCategory
    rationale: str = Field(min_length=10, max_length=2000)
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    needs_human_review: bool = False
    duplicate_of: str | None = None

    @model_validator(mode="after")
    def validate_duplicate_reference(self):
        if self.category == "duplicate" and not self.duplicate_of:
            raise ValueError("A duplicate classification must reference an existing issue.")
        if self.category != "duplicate" and self.duplicate_of:
            raise ValueError("duplicate_of can only be set for duplicate classifications.")
        return self
