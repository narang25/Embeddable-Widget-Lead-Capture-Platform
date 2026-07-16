"""Test CORS preflight and cross-origin behavior."""
import pytest


@pytest.mark.asyncio
async def test_cors_preflight_returns_correct_headers(client):
    """OPTIONS request to /submissions should return CORS headers."""
    resp = await client.options(
        "/submissions/",
        headers={
            "Origin": "https://customer-site.example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert resp.status_code == 200
    assert "access-control-allow-origin" in resp.headers
    assert resp.headers["access-control-allow-origin"] == "*"


@pytest.mark.asyncio
async def test_cors_preflight_on_config_endpoint(client, authed_client, widget_id):
    """OPTIONS request to /embed/{id}/config should return CORS headers."""
    resp = await client.options(
        f"/embed/{widget_id}/config",
        headers={
            "Origin": "https://another-site.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "*"


@pytest.mark.asyncio
async def test_cross_origin_post_accepted(client, authed_client, widget_id):
    """A POST from a different origin should be accepted (not blocked by CORS)."""
    import time
    resp = await client.post(
        "/submissions/",
        json={
            "widget_id": widget_id,
            "data": {"email": "visitor@example.com", "name": "Test"},
            "page_load_ts": time.time() - 10,
        },
        headers={"Origin": "https://customer-site.example.com"},
    )
    assert resp.status_code == 201
