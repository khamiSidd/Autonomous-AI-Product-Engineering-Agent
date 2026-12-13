import hmac
import json
import logging
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api.routes.auth import router as auth_router
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.issues import router as issues_router
from backend.app.api.routes.knowledge import router as knowledge_router
from backend.app.api.routes.metrics import router as metrics_router
from backend.app.api.routes.product_management import router as product_management_router
from backend.app.core.config import settings
from backend.app.database.session import init_db
from backend.app.observability.metrics import http_metrics
from backend.app.security.auth import get_current_user

logger = logging.getLogger("agent.http")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise database tables before serving requests."""
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description="An AI-native platform for business issue and product requirement workflows.",
    version="0.4.0",
    lifespan=lifespan,
)

# Local Vite development and preview origins. Production deployments should
# replace this allowlist with the deployed frontend's exact origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:4173", "http://127.0.0.1:4173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_observability_and_api_key(request: Request, call_next):
    """Log request metadata, collect metrics, and optionally protect API routes."""
    request_id = str(uuid4())
    started = time.perf_counter()
    status_code = 500
    response = None

    try:
        protected_prefix = settings.api_v1_prefix.rstrip("/") + "/"
        if settings.api_access_token and (
            request.url.path == settings.api_v1_prefix
            or request.url.path.startswith(protected_prefix)
        ):
            supplied = request.headers.get("X-API-Key", "")
            if not supplied or not hmac.compare_digest(
                supplied.encode("utf-8"), settings.api_access_token.encode("utf-8")
            ):
                response = JSONResponse(status_code=401, content={"detail": "A valid API key is required."})
            else:
                response = await call_next(request)
        else:
            response = await call_next(request)

        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        duration = time.perf_counter() - started
        route = request.scope.get("route")
        route_label = getattr(route, "path", "unmatched")
        http_metrics.record(request.method.upper(), route_label, status_code, duration)
        logger.info(json.dumps({
            "event": "http_request", "request_id": request_id, "method": request.method.upper(),
            "route": route_label, "status_code": status_code,
            "duration_ms": round(duration * 1000, 2),
        }, separators=(",", ":")))


app.include_router(health_router)
app.include_router(metrics_router)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
# All business API routers require an authenticated, active workspace user.
app.include_router(issues_router, prefix=settings.api_v1_prefix, dependencies=[Depends(get_current_user)])
app.include_router(knowledge_router, prefix=settings.api_v1_prefix, dependencies=[Depends(get_current_user)])
app.include_router(product_management_router, prefix=settings.api_v1_prefix, dependencies=[Depends(get_current_user)])
