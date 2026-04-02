# >> FastAPI Application Factory
# Single entry point — registers all routes, middleware, and lifecycle events.

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import fraud, health, pricing

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup / shutdown lifecycle."""
    logger.info("starting", app=settings.app_name, version=settings.app_version)
    # >> Load ML models into memory on startup
    from core.model_registry import registry
    registry.load_all()
    logger.info("models_loaded", count=registry.count())
    yield
    # >> Cleanup on shutdown
    registry.unload_all()
    logger.info("shutdown_complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs" if settings.debug else None,
        lifespan=lifespan,
    )

    # >> Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["POST"],
        allow_headers=["*"],
    )

    # >> Routes
    app.include_router(health.router, tags=["health"])
    app.include_router(fraud.router, prefix="/api/v1", tags=["fraud"])
    app.include_router(pricing.router, prefix="/api/v1", tags=["pricing"])

    return app
