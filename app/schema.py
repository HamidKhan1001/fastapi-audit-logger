from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class AuditEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Actor
    user_id: Optional[str] = None
    client_ip: str
    user_agent: Optional[str] = None

    # Request
    method: str
    path: str
    query_params: dict[str, Any] = Field(default_factory=dict)
    request_body: Optional[dict[str, Any]] = None

    # Response
    status_code: int
    response_time_ms: float

    # Context
    app_env: str
    trace_id: Optional[str] = None


class AuditEventSummary(BaseModel):
    event_id: UUID
    timestamp: datetime
    user_id: Optional[str]
    client_ip: str
    method: str
    path: str
    status_code: int
    response_time_ms: float
