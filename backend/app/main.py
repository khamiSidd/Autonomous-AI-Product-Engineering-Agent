from fastapi import FastAPI

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.issues import router as issues_router
from backend.app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="An AI-native platform for business issue and product requirement workflows.",
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(issues_router, prefix=settings.api_v1_prefix)
