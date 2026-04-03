# =============================================================================
# health.py — Health Check (ตรวจสอบว่า server ยังทำงานอยู่ไหม)
# =============================================================================
#
# Endpoints:
#   GET /healthz → ตอบ "ok" เสมอ (liveness probe)
#   GET /ready   → ตอบ "ready" เมื่อ model โหลดแล้ว (readiness probe)
# =============================================================================

from fastapi import APIRouter

from app.config import settings
from core.model_registry import registry

router = APIRouter()


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    """Liveness — server ยังอยู่ไหม?"""
    return {"status": "ok"}


@router.get("/ready")
async def readiness() -> dict[str, object]:
    """Readiness — model โหลดพร้อมรับ request แล้วหรือยัง?"""
    loaded = registry.count()
    return {
        "status": "ready" if loaded > 0 else "not_ready",
        "models_loaded": loaded,
        "version": settings.app_version,
    }
