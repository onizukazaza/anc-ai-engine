# =============================================================================
# main.py — จุดเริ่มต้นของ FastAPI (Application Factory + Module Auto-Discovery)
# =============================================================================
#
# Modular Monolith Architecture:
#   - ทุก AI module อยู่ใน modules/ (fraud, pricing, ocr, ...)
#   - แต่ละ module มี engine, preprocessor, schema, routes ในตัวเอง
#   - main.py auto-discover modules ที่มี routes.py → ลงทะเบียนอัตโนมัติ
#
# Flow ทั้งหมด:
#   startup  → โหลด ML models เข้า memory + discover modules
#   request  → route → engine → predict → response
#   shutdown → ปล่อย models ออกจาก memory
#
# เรียกใช้:
#   uvicorn app.main:create_app --factory --reload --port 8000
# =============================================================================

import importlib
import pkgutil
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import health

logger = structlog.get_logger()


# ── Module Auto-Discovery ────────────────────────────────
def _discover_module_routers() -> list[tuple[str, object]]:
    """สแกน modules/ → หา module ที่มี routes.py → คืน (name, router)."""
    import modules

    discovered: list[tuple[str, object]] = []

    for module_info in pkgutil.iter_modules(modules.__path__):
        module_name = module_info.name
        try:
            routes_mod = importlib.import_module(f"modules.{module_name}.routes")
            if hasattr(routes_mod, "router"):
                discovered.append((module_name, routes_mod.router))
                logger.info("module_discovered", module=module_name)
        except ImportError:
            logger.debug("module_no_routes", module=module_name)

    return discovered


# ── Step 1: Lifecycle (เกิดอะไรตอนเปิด/ปิด server) ──────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # ตอนเปิด: โหลด .onnx models เข้า memory
    from core.model_registry import registry

    logger.info("starting", app=settings.app_name, version=settings.app_version)
    registry.load_all()
    logger.info("models_loaded", count=registry.count())

    yield  # ← server ทำงานอยู่ตรงนี้

    # ตอนปิด: ปล่อย memory
    registry.unload_all()
    logger.info("shutdown_complete")


# ── Step 2: สร้าง FastAPI app ────────────────────────────
def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs" if settings.debug else None,  # production ปิด Swagger
        lifespan=lifespan,
    )

    # ── Step 3: Middleware (กรอง request ก่อนเข้า route) ──
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,  # จำกัดให้แค่ Go API เรียกได้
        allow_methods=["POST"],               # ML ใช้แค่ POST
        allow_headers=["*"],
    )

    # ── Step 4: ลงทะเบียน Routes ─────────────────────────
    # 4a: Health check (ไม่ใช่ module — อยู่ใน app/routes/ เหมือนเดิม)
    app.include_router(health.router, tags=["health"])

    # 4b: Auto-discover modules → ลงทะเบียน routes อัตโนมัติ
    for module_name, router in _discover_module_routers():
        app.include_router(router, prefix="/api/v1")
        logger.info("module_registered", module=module_name)

    return app
