"""Test input validation on the submission endpoint."""
import time
import pytest


@pytest.mark.asyncio
async def test_missing_required_field_rejected(client, authed_client, widget_id):
    """Submission missing a required field should return 400."""
    resp = await client.post("/submissions/", json={
        "widget_id": widget_id,
        "data": {"email": "test@example.com"},  # Missing "name"
        "page_load_ts": time.time() - 10,
    })
    assert resp.status_code == 400
    assert "name" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_empty_required_field_rejected(client, authed_client, widget_id):
    """Submission with an empty required field should return 400."""
    resp = await client.post("/submissions/", json={
        "widget_id": widget_id,
        "data": {"email": "", "name": "Test"},
        "page_load_ts": time.time() - 10,
    })
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_field_exceeding_max_length_rejected(client, authed_client, widget_id):
    """Submission with a field over 500 characters should return 400."""
    resp = await client.post("/submissions/", json={
        "widget_id": widget_id,
        "data": {"email": "x" * 501, "name": "Test"},
        "page_load_ts": time.time() - 10,
    })
    assert resp.status_code == 400
    assert "maximum length" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_nonexistent_widget_returns_404(client):
    """Submission to a widget that doesn't exist should return 404."""
    resp = await client.post("/submissions/", json={
        "widget_id": 99999,
        "data": {"email": "test@example.com"},
        "page_load_ts": time.time() - 10,
    })
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_valid_submission_returns_201(client, authed_client, widget_id):
    """A valid submission should return 201."""
    resp = await client.post("/submissions/", json={
        "widget_id": widget_id,
        "data": {"email": "valid@example.com", "name": "Alice"},
        "page_load_ts": time.time() - 10,
    })
    assert resp.status_code == 201
    assert resp.json()["status"] == "received"
