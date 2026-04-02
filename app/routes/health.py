# >> Health check endpoint — K8s liveness/readiness probe.

from fastapi import APIRouter

from app.config import settings
from core.model_registry import registry

router = APIRouter()


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def readiness() -> dict[str, object]:
    models_loaded = registry.count()
    return {
        "status": "ready" if models_loaded > 0 else "not_ready",
        "models_loaded": models_loaded,
        "version": settings.app_version,
    }
