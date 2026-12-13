import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select

from backend.app.core.config import settings
from backend.app.database.models import KnowledgeRecord
from backend.app.database.session import SessionLocal, init_db
from backend.app.knowledge.embeddings import (
    build_embedding_provider,
    cosine_similarity,
)


class KnowledgeService:
    """Stores source-aware knowledge and retrieves relevant active records."""

    def __init__(self, embedding_provider=None) -> None:
        self.embedding_provider = embedding_provider or build_embedding_provider()

    @staticmethod
    def _normalise_title(value: str) -> str:
        return " ".join(re.findall(r"[a-z0-9]+", value.lower()))

    @classmethod
    def _conflict_key(cls, record: KnowledgeRecord) -> str:
        entity_key = (record.extra_metadata or {}).get("entity_key")
        if entity_key:
            return f"entity:{entity_key}"
        return f"title:{cls._normalise_title(record.title)}"

    def add_document(
        self,
        *,
        title: str,
        content: str,
        source_type: str,
        source_id: str | None = None,
        source_updated_at: datetime | None = None,
        version: str | None = None,
        supersedes_id: str | None = None,
        metadata: dict | None = None,
    ) -> dict:
        """Insert or refresh a source record and optionally supersede an older version."""

        init_db()
        embedding = self.embedding_provider.embed_documents([f"{title}\n{content}"])[0]
        now = datetime.now(timezone.utc)

        with SessionLocal() as session:
            if supersedes_id:
                previous = session.get(KnowledgeRecord, supersedes_id)
                if previous is None:
                    raise ValueError("The superseded knowledge record does not exist.")
                previous.is_active = False

            existing = None
            if source_id:
                existing = session.scalar(
                    select(KnowledgeRecord).where(
                        KnowledgeRecord.source_type == source_type,
                        KnowledgeRecord.source_id == source_id,
                        KnowledgeRecord.is_active.is_(True),
                    )
                )

            if existing:
                existing.title = title
                existing.content = content
                existing.source_updated_at = source_updated_at
                existing.version = version
                existing.extra_metadata = metadata or {}
                existing.embedding = embedding
                existing.ingested_at = now
                record = existing
            else:
                record = KnowledgeRecord(
                    knowledge_id=str(uuid4()),
                    title=title,
                    content=content,
                    source_type=source_type,
                    source_id=source_id,
                    source_updated_at=source_updated_at,
                    ingested_at=now,
                    version=version,
                    is_active=True,
                    supersedes_id=supersedes_id,
                    extra_metadata=metadata or {},
                    embedding=embedding,
                )
                session.add(record)

            session.commit()
            session.refresh(record)
            return self._serialise(record, similarity=1.0, possible_conflict=False)

    def search(
        self,
        query: str,
        *,
        limit: int = 5,
        source_types: list[str] | None = None,
        exclude_source_id: str | None = None,
    ) -> list[dict]:
        """Rank active records by cosine similarity and expose freshness metadata.

        The prototype loads active embeddings and ranks them in Python. This is
        suitable for a small assignment sandbox; a large deployment should move
        similarity search into pgvector or a dedicated vector database.
        """

        init_db()
        query_embedding = self.embedding_provider.embed_query(query)
        with SessionLocal() as session:
            statement = select(KnowledgeRecord).where(KnowledgeRecord.is_active.is_(True))
            if source_types:
                statement = statement.where(KnowledgeRecord.source_type.in_(source_types))
            if exclude_source_id:
                statement = statement.where(
                    (KnowledgeRecord.source_id.is_(None))
                    | (KnowledgeRecord.source_id != exclude_source_id)
                )

            records = session.scalars(statement).all()
            ranked = [
                (record, cosine_similarity(query_embedding, record.embedding))
                for record in records
            ]
            ranked.sort(key=lambda item: item[1], reverse=True)
            ranked = [item for item in ranked if item[1] > 0.05][: max(1, min(limit, 20))]

            conflict_counts: dict[str, int] = {}
            for record, _ in ranked:
                key = self._conflict_key(record)
                conflict_counts[key] = conflict_counts.get(key, 0) + 1

            return [
                self._serialise(
                    record,
                    similarity=score,
                    possible_conflict=conflict_counts.get(self._conflict_key(record), 0) > 1,
                )
                for record, score in ranked
            ]

    def retrieve_issue_context(
        self,
        state: dict,
        *,
        limit: int = 5,
    ) -> tuple[list[dict], list[dict]]:
        """Return general RAG context and historical issue candidates for a workflow."""

        messages = state.get("messages", [])
        query = " ".join(
            [state.get("description", "")]
            + [
                message.get("content", "")
                for message in messages
                if message.get("role") == "user"
            ]
        )
        results = self.search(
            query,
            limit=limit,
            exclude_source_id=state.get("issue_id"),
        )
        historical_issues = [
            {
                "issue_id": item["source_id"],
                "description": item["title"],
                "status": item["metadata"].get("status", "unknown"),
                "similarity": item["similarity"],
                "source_updated_at": item["source_updated_at"],
            }
            for item in results
            if item["source_type"] == "historical_issue" and item["source_id"]
        ]
        return results, historical_issues

    def upsert_issue(self, state: dict) -> dict:
        """Add/update an issue as historical knowledge for future retrieval."""

        requirements = state.get("requirements", {})
        classification = state.get("classification") or {}
        content_lines = [
            f"Description: {state.get('description', '')}",
            f"Status: {state.get('status', 'unknown')}",
            f"Requirements: {requirements}",
            f"Classification: {classification}",
        ]
        return self.add_document(
            title=state.get("description", "Untitled issue"),
            content="\n".join(content_lines),
            source_type="historical_issue",
            source_id=state.get("issue_id"),
            source_updated_at=datetime.now(timezone.utc),
            metadata={
                "status": state.get("status", "unknown"),
                "classification": classification.get("category"),
            },
        )

    @staticmethod
    def _serialise(
        record: KnowledgeRecord,
        *,
        similarity: float,
        possible_conflict: bool,
    ) -> dict:
        now = datetime.now(timezone.utc)
        updated_at = record.source_updated_at
        if updated_at and updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=timezone.utc)
        stale = (
            None
            if updated_at is None
            else updated_at < now - timedelta(days=settings.knowledge_stale_days)
        )
        return {
            "knowledge_id": record.knowledge_id,
            "title": record.title,
            "content": record.content[:4000],
            "source_type": record.source_type,
            "source_id": record.source_id,
            "source_updated_at": updated_at.isoformat() if updated_at else None,
            "ingested_at": record.ingested_at.isoformat() if record.ingested_at else None,
            "version": record.version,
            "is_stale": stale,
            "possible_conflict": possible_conflict,
            "similarity": round(float(similarity), 4),
            "metadata": record.extra_metadata or {},
        }


knowledge_service = KnowledgeService()
