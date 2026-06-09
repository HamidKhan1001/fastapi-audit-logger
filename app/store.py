"""In-memory audit log store for demo and testing. Replace with DB in production."""
from collections import deque
from typing import Optional
from uuid import UUID

from app.schema import AuditEvent

_MAX_EVENTS = 1000
_events: deque[AuditEvent] = deque(maxlen=_MAX_EVENTS)


def append(event: AuditEvent) -> None:
    _events.appendleft(event)


def all_events() -> list[AuditEvent]:
    return list(_events)


def get_by_id(event_id: UUID) -> Optional[AuditEvent]:
    return next((e for e in _events if e.event_id == event_id), None)


def filter_by_user(user_id: str) -> list[AuditEvent]:
    return [e for e in _events if e.user_id == user_id]


def clear() -> None:
    _events.clear()
