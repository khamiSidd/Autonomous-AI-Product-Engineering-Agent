from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


KnowledgeSourceType = Literal[
    "product_document",
    "historical_issue",
    "prd",
    "business_rule",
]


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=500)
    content: str = Field(min_length=10, max_length=20000)
    source_type: KnowledgeSourceType
    source_id: str | None = Field(default=None, max_length=128)
    source_updated_at: datetime | None = None
    version: str | None = Field(default=None, max_length=64)
    supersedes_id: str | None = Field(default=None, max_length=36)
    metadata: dict = Field(default_factory=dict)

    model_config = ConfigDict(str_strip_whitespace=True)


class KnowledgeResult(BaseModel):
    knowledge_id: str
    title: str
    content: str
    source_type: str
    source_id: str | None
    source_updated_at: str | None
    ingested_at: str | None
    version: str | None
    is_stale: bool | None
    possible_conflict: bool
    similarity: float
    metadata: dict = Field(default_factory=dict)


class KnowledgeSearchResponse(BaseModel):
    query: str
    results: list[KnowledgeResult]
