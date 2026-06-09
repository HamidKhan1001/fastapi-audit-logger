"""
AuditLogMiddleware

Intercepts every write operation (POST, PUT, PATCH, DELETE), extracts:
  - authenticated user ID from request.state (set by upstream auth middleware)
  - real client IP (X-Forwarded-For aware)
  - sanitized + masked request body
  - response status code and wall-clock latency

The audit event is dispatched to the configured sink via FastAPI BackgroundTasks,
so the HTTP response is returned to the caller before any I/O to the log backend.
"""
import json
import logging
import time
import uuid
from typing import Any

from fastapi import BackgroundTasks, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.config import settings
from app.masking import mask_sensitive
from app.schema import AuditEvent
from app.sinks import get_sink

logger = logging.getLogger(__name__)

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
MAX_BODY_BYTES = 64 * 1024  # 64 KB cap — prevents OOM on large uploads


class AuditLogMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self._sink = get_sink()

    async def dispatch(self, request: Request, call_next):
        if request.method not in WRITE_METHODS:
            return await call_next(request)

        trace_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.trace_id = trace_id

        body_data = await self._parse_body(request)

        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000

        event = AuditEvent(
            timestamp=__import__("datetime").datetime.utcnow(),
            user_id=getattr(request.state, "user_id", None),
            client_ip=self._client_ip(request),
            user_agent=request.headers.get("User-Agent"),
            method=request.method,
            path=request.url.path,
            query_params=dict(request.query_params),
            request_body=mask_sensitive(body_data) if body_data else None,
            status_code=response.status_code,
            response_time_ms=round(elapsed_ms, 3),
            app_env=settings.app_env,
            trace_id=trace_id,
        )

        # Non-blocking: response is already streamed back; sink runs in background
        background = BackgroundTasks()
        background.add_task(self._emit, event)
        response.background = background

        response.headers["X-Trace-ID"] = trace_id
        return response

    async def _emit(self, event: AuditEvent) -> None:
        try:
            await self._sink(event)
        except Exception as exc:
            logger.error("audit sink error event=%s err=%s", event.event_id, exc)

    @staticmethod
    async def _parse_body(request: Request) -> dict[str, Any] | None:
        content_type = request.headers.get("Content-Type", "")
        try:
            raw = await request.body()
            if not raw or len(raw) > MAX_BODY_BYTES:
                return None
            if "application/json" in content_type:
                return json.loads(raw)
            if "application/x-www-form-urlencoded" in content_type:
                from urllib.parse import parse_qs
                return {k: v[0] if len(v) == 1 else v for k, v in parse_qs(raw.decode()).items()}
        except Exception:
            pass
        return None

    @staticmethod
    def _client_ip(request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"
