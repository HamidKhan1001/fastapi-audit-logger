from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app import store
from app.schema import AuditEvent, AuditEventSummary

router = APIRouter(prefix="/audit", tags=["Audit Logs"])


@router.get("", response_model=list[AuditEventSummary])
async def list_events(
    limit: int = Query(50, ge=1, le=500),
    user_id: Optional[str] = Query(None),
):
    """Return recent audit events, optionally filtered by user."""
    events = store.filter_by_user(user_id) if user_id else store.all_events()
    return [AuditEventSummary(**e.model_dump()) for e in events[:limit]]


@router.get("/{event_id}", response_model=AuditEvent)
async def get_event(event_id: UUID):
    """Return full audit event details including masked request body."""
    event = store.get_by_id(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Audit event not found.")
    return event
