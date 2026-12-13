from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.knowledge.service import knowledge_service
from backend.app.database.models import UserRecord
from backend.app.security.auth import require_roles
from backend.app.schemas.knowledge import (
    KnowledgeDocumentCreate,
    KnowledgeResult,
    KnowledgeSearchResponse,
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post(
    "/documents",
    response_model=KnowledgeResult,
    status_code=status.HTTP_201_CREATED,
)
def add_knowledge_document(payload: KnowledgeDocumentCreate, _: UserRecord = Depends(require_roles("product_manager"))) -> KnowledgeResult:
    """Ingest an organisational document with source and version metadata."""

    try:
        record = knowledge_service.add_document(
            title=payload.title,
            content=payload.content,
            source_type=payload.source_type,
            source_id=payload.source_id,
            source_updated_at=payload.source_updated_at,
            version=payload.version,
            supersedes_id=payload.supersedes_id,
            metadata=payload.metadata,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return KnowledgeResult.model_validate(record)


@router.get("/search", response_model=KnowledgeSearchResponse)
def search_knowledge(
    q: str = Query(min_length=2, max_length=2000),
    limit: int = Query(default=5, ge=1, le=20),
) -> KnowledgeSearchResponse:
    """Retrieve relevant active knowledge and expose source freshness."""

    results = knowledge_service.search(q, limit=limit)
    return KnowledgeSearchResponse(query=q, results=results)
