import logging

from fastapi import FastAPI
from contextlib import asynccontextmanager

from app import store
from app.middleware import AuditLogMiddleware
from app.routers import audit, demo
from app.sinks import stdout_sink

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

# Wire the in-memory store sink so audit events are queryable via /audit
_original_sink = None


async def _store_and_log_sink(event):
    store.append(event)
    await stdout_sink(event)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    store.clear()


app = FastAPI(
    title="FastAPI Audit Logger",
    description=(
        "Compliance middleware that captures every write operation into a structured "
        "audit trail — non-blocking via BackgroundTasks, with automatic sensitive-field masking."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Patch middleware to use the composite sink
import app.middleware as _mw_module
_mw_module.get_sink = lambda: _store_and_log_sink  # type: ignore

app.add_middleware(AuditLogMiddleware)
app.include_router(audit.router)
app.include_router(demo.router)


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "total_audit_events": len(store.all_events())}
