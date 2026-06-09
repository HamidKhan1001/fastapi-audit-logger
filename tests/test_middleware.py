import asyncio
import pytest

from app import store


@pytest.mark.asyncio
async def test_post_creates_audit_event(client):
    resp = await client.post(
        "/api/users",
        json={"username": "alice", "email": "alice@example.com", "password": "secret123"},
        headers={"X-User-ID": "user_001"},
    )
    assert resp.status_code == 201

    await asyncio.sleep(0.05)

    events = store.all_events()
    assert len(events) == 1
    ev = events[0]
    assert ev.method == "POST"
    assert ev.path == "/api/users"
    assert ev.user_id == "user_001"
    assert ev.status_code == 201


def test_password_masked_in_audit_body(client):
    import asyncio

    async def _run():
        await client.post(
            "/api/users",
            json={"username": "bob", "email": "bob@example.com", "password": "hunter2"},
            headers={"X-User-ID": "user_002"},
        )
        await asyncio.sleep(0.05)
        events = store.all_events()
        assert events[0].request_body["password"] == "**REDACTED**"
        assert events[0].request_body["email"] == "bob@example.com"

    asyncio.get_event_loop().run_until_complete(_run())


@pytest.mark.asyncio
async def test_payment_sensitive_fields_masked(client):
    resp = await client.post(
        "/api/payments",
        json={"amount": 99.99, "currency": "USD", "credit_card": "4111111111111111", "cvv": "123"},
        headers={"X-User-ID": "user_003"},
    )
    assert resp.status_code == 201

    await asyncio.sleep(0.05)

    ev = store.all_events()[0]
    assert ev.request_body["credit_card"] == "**REDACTED**"
    assert ev.request_body["cvv"] == "**REDACTED**"
    assert ev.request_body["amount"] == 99.99


@pytest.mark.asyncio
async def test_get_does_not_create_audit_event(client):
    resp = await client.get("/api/users/nobody")
    assert resp.status_code == 200
    await asyncio.sleep(0.05)
    assert len(store.all_events()) == 0


@pytest.mark.asyncio
async def test_delete_creates_audit_event(client):
    await client.post(
        "/api/users",
        json={"username": "carol", "email": "carol@example.com", "password": "pw"},
        headers={"X-User-ID": "user_004"},
    )
    await asyncio.sleep(0.05)
    store.clear()

    resp = await client.delete("/api/users/carol", headers={"X-User-ID": "user_004"})
    assert resp.status_code == 204
    await asyncio.sleep(0.05)

    events = store.all_events()
    assert len(events) == 1
    assert events[0].method == "DELETE"


@pytest.mark.asyncio
async def test_trace_id_in_response_header(client):
    resp = await client.post(
        "/api/users",
        json={"username": "dave", "email": "dave@example.com", "password": "pw"},
    )
    assert "x-trace-id" in resp.headers


@pytest.mark.asyncio
async def test_client_ip_captured(client):
    await client.post(
        "/api/users",
        json={"username": "eve", "email": "eve@example.com", "password": "pw"},
        headers={"X-Forwarded-For": "203.0.113.42"},
    )
    await asyncio.sleep(0.05)
    ev = store.all_events()[0]
    assert ev.client_ip == "203.0.113.42"


@pytest.mark.asyncio
async def test_audit_list_endpoint(client):
    await client.post(
        "/api/users",
        json={"username": "frank", "email": "f@example.com", "password": "pw"},
        headers={"X-User-ID": "user_005"},
    )
    await asyncio.sleep(0.05)

    resp = await client.get("/audit")
    assert resp.status_code == 200
    events = resp.json()
    assert len(events) >= 1
    assert events[0]["method"] == "POST"


@pytest.mark.asyncio
async def test_audit_filter_by_user(client):
    await client.post(
        "/api/users",
        json={"username": "grace", "email": "g@example.com", "password": "pw"},
        headers={"X-User-ID": "filter_user"},
    )
    await asyncio.sleep(0.05)

    resp = await client.get("/audit?user_id=filter_user")
    assert resp.status_code == 200
    assert all(e["user_id"] == "filter_user" for e in resp.json())
