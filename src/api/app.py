"""FastAPI app entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from src.api.middleware import RequestContextMiddleware, register_error_handlers
from src.api.routes import (
    analytics,
    auth,
    intelligence,
    job_search,
    knowledge,
    profiles,
    sessions,
    users,
    websocket,
)
from src.config import settings
from src.database import close_engine, healthcheck
from src.utils.logging import configure_logging, get_logger
from src.utils.metrics import registry
from src.utils.redis_client import close_redis

logger = get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("startup", environment=settings.environment)
    yield
    await close_redis()
    await close_engine()
    logger.info("shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Adaptive Web Automation Agent API",
        version="1.0.0",
        docs_url="/docs",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)

    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(users.router, prefix=api_prefix)
    app.include_router(profiles.router, prefix=api_prefix)
    app.include_router(sessions.router, prefix=api_prefix)
    app.include_router(intelligence.router, prefix=api_prefix)
    app.include_router(knowledge.router, prefix=api_prefix)
    app.include_router(analytics.router, prefix=api_prefix)
    app.include_router(job_search.router, prefix=api_prefix)
    app.include_router(websocket.router)

    @app.get("/health")
    async def health():
        db_ok = await healthcheck()
        return {"status": "ok" if db_ok else "degraded", "db": db_ok}

    @app.get("/metrics")
    async def metrics():
        return PlainTextResponse(generate_latest(registry).decode(), media_type=CONTENT_TYPE_LATEST)

    dashboard_path = Path(__file__).parent / "static" / "dashboard.html"

    @app.get("/", include_in_schema=False)
    async def dashboard():
        return FileResponse(dashboard_path)

    return app


app = create_app()
