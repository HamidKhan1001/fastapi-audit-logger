"""
Audit log sinks — pluggable backends that receive a fully-built AuditEvent.

Each sink is a plain async function so it can be swapped or composed freely.
BackgroundTasks in the middleware calls the active sink without blocking the
HTTP response.
"""
import json
import logging
from typing import Callable, Awaitable

import httpx

from app.config import settings
from app.schema import AuditEvent

logger = logging.getLogger("audit")

# --------------------------------------------------------------------------- #
# Built-in sinks
# --------------------------------------------------------------------------- #

async def stdout_sink(event: AuditEvent) -> None:
    """Emit JSON to stdout — useful for structured log aggregators (Datadog, CloudWatch)."""
    logger.info(event.model_dump_json())


async def http_sink(event: AuditEvent) -> None:
    """POST the event to an external logging service (Splunk, Elasticsearch, etc.)."""
    if not settings.external_log_url:
        logger.warning("http_sink: EXTERNAL_LOG_URL not configured, dropping event %s", event.event_id)
        return

    async with httpx.AsyncClient(timeout=5) as client:
        try:
            resp = await client.post(
                settings.external_log_url,
                content=event.model_dump_json(),
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("audit http_sink failed event=%s err=%s", event.event_id, exc)


async def multi_sink(*sinks: Callable[[AuditEvent], Awaitable[None]]) -> Callable[[AuditEvent], Awaitable[None]]:
    """Fan-out: forward the event to multiple sinks concurrently."""
    import asyncio

    async def _dispatch(event: AuditEvent) -> None:
        await asyncio.gather(*(s(event) for s in sinks), return_exceptions=True)

    return _dispatch


# --------------------------------------------------------------------------- #
# Sink registry
# --------------------------------------------------------------------------- #

_REGISTRY: dict[str, Callable[[AuditEvent], Awaitable[None]]] = {
    "stdout": stdout_sink,
    "http": http_sink,
}


def get_sink() -> Callable[[AuditEvent], Awaitable[None]]:
    sink = _REGISTRY.get(settings.audit_log_sink, stdout_sink)
    return sink
