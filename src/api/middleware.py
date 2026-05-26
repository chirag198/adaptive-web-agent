"""HTTP middleware: request logging, metrics, error handler."""
from __future__ import annotations

import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.exceptions import AppException
from src.utils.logging import get_logger
from src.utils.metrics import http_request_duration_seconds, http_requests_total

logger = get_logger("api")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration = time.perf_counter() - start
            http_requests_total.labels(
                method=request.method, path=request.url.path, status=500
            ).inc()
            http_request_duration_seconds.labels(
                method=request.method, path=request.url.path
            ).observe(duration)
            raise
        duration = time.perf_counter() - start
        http_requests_total.labels(
            method=request.method, path=request.url.path, status=response.status_code
        ).inc()
        http_request_duration_seconds.labels(
            method=request.method, path=request.url.path
        ).observe(duration)
        response.headers["X-Request-Id"] = request_id
        logger.info(
            "request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=int(duration * 1000),
            request_id=request_id,
        )
        return response


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def _app_exc(_request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )
