# FastAPI Audit Logger

Compliance middleware that intercepts every write operation and records a structured audit trail — non-blocking via `BackgroundTasks`, with automatic sensitive-field masking.

## Architecture

```
POST/PUT/PATCH/DELETE request
        │
        ▼
AuditLogMiddleware
  ├─ Parse & clone request body (64 KB cap)
  ├─ Call next() → response returned to client immediately
  ├─ Build AuditEvent (user_id, IP, method, path, masked body, status, latency)
  └─ BackgroundTasks → Sink (stdout / HTTP / multi)
            ├─ stdout_sink  → structured JSON log
            └─ http_sink    → POST to Splunk/Elasticsearch/custom endpoint
```

## Key Features

| Feature | Detail |
|---|---|
| Non-blocking sink | `BackgroundTasks` — response sent before any log I/O |
| Sensitive masking | Recursive key-match with configurable `SENSITIVE_KEYS` list |
| Pluggable sinks | `stdout`, `http`, or `multi_sink` fan-out |
| X-Forwarded-For | Real IP extraction behind proxies/load balancers |
| Trace ID | Auto-generated per request, echoed in `X-Trace-ID` header |
| Write-only scope | GET/HEAD/OPTIONS skipped — zero overhead on reads |
| Body size guard | 64 KB cap prevents OOM on large file uploads |

## Quick Start

```bash
# Install
pip install -r requirements.txt

# Run (stdout logging by default)
uvicorn app.main:app --reload

# Create a user (password gets masked in audit log)
curl -X POST http://localhost:8000/api/users \
  -H "Content-Type: application/json" \
  -H "X-User-ID: user_42" \
  -d '{"username": "alice", "email": "alice@example.com", "password": "s3cr3t"}'

# Process a payment (credit_card + cvv masked)
curl -X POST http://localhost:8000/api/payments \
  -H "Content-Type: application/json" \
  -H "X-User-ID: user_42" \
  -d '{"amount": 99.99, "currency": "USD", "credit_card": "4111111111111111", "cvv": "123"}'

# Query audit log
curl http://localhost:8000/audit
curl "http://localhost:8000/audit?user_id=user_42"
```

## Masked Audit Event Example

```json
{
  "event_id": "3f2a1b4c-...",
  "timestamp": "2026-06-09T10:00:00",
  "user_id": "user_42",
  "client_ip": "203.0.113.1",
  "method": "POST",
  "path": "/api/users",
  "request_body": {
    "username": "alice",
    "email": "alice@example.com",
    "password": "**REDACTED**"
  },
  "status_code": 201,
  "response_time_ms": 4.21,
  "trace_id": "abc-..."
}
```

## Configuration

```
AUDIT_LOG_SINK=stdout            # stdout | http
EXTERNAL_LOG_URL=https://...     # required when sink=http
SENSITIVE_KEYS=password,credit_card,ssn,token,secret,cvv,pin
APP_ENV=production
```

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/audit` | List recent audit events (supports `?user_id=` filter) |
| `GET` | `/audit/{event_id}` | Full event detail with masked body |
| `GET` | `/health` | App health + total event count |

## Running Tests

```bash
pytest tests/ -v
```

## FAANG Signal

- **Zero-cost reads**: middleware exits immediately for non-write methods
- **Compliance-safe**: sensitive fields never reach log storage
- **Latency-transparent**: `BackgroundTasks` ensures log I/O never adds to p99
- **Pluggable**: swap sinks without touching middleware or route code
- **IP-aware**: handles proxy chains correctly via `X-Forwarded-For`
