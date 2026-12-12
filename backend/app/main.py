from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.issues import router as issues_router
from backend.app.api.routes.knowledge import router as knowledge_router
from backend.app.api.routes.product_management import router as product_management_router
from backend.app.core.config import settings
from backend.app.database.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise database tables before serving requests."""

    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description="An AI-native platform for business issue and product requirement workflows.",
    version="0.3.0",
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(issues_router, prefix=settings.api_v1_prefix)
app.include_router(knowledge_router, prefix=settings.api_v1_prefix)
app.include_router(product_management_router, prefix=settings.api_v1_prefix)
