from fastapi import APIRouter
from fastapi.responses import Response

from backend.app.observability.metrics import http_metrics

router = APIRouter(tags=["observability"])


@router.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    """Expose low-cardinality Prometheus text metrics."""

    return Response(
        content=http_metrics.render_prometheus(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )
