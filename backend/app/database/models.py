from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class IssueRecord(Base):
    __tablename__ = "issues"

    issue_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
    state_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)

    messages: Mapped[list["IssueMessageRecord"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan", order_by="IssueMessageRecord.sequence"
    )
    events: Mapped[list["IssueEventRecord"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan", order_by="IssueEventRecord.sequence"
    )


class IssueMessageRecord(Base):
    __tablename__ = "issue_messages"
    __table_args__ = (UniqueConstraint("issue_id", "sequence", name="uq_issue_message_sequence"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[str] = mapped_column(
        ForeignKey("issues.issue_id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    issue: Mapped["IssueRecord"] = relationship(back_populates="messages")


class IssueEventRecord(Base):
    __tablename__ = "issue_events"
    __table_args__ = (UniqueConstraint("issue_id", "sequence", name="uq_issue_event_sequence"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[str] = mapped_column(
        ForeignKey("issues.issue_id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    issue: Mapped["IssueRecord"] = relationship(back_populates="events")


class KnowledgeRecord(Base):
    __tablename__ = "knowledge_documents"
    __table_args__ = (
        Index("ix_knowledge_source", "source_type", "source_id"),
        Index("ix_knowledge_active", "is_active"),
    )

    knowledge_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    source_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    supersedes_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    extra_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(JSON, nullable=False)
