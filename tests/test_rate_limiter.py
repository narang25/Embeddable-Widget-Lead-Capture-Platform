"""Test that the rate limiter triggers under a burst."""
import time
import pytest
from app.middleware.rate_limiter import rate_limiter


@pytest.mark.asyncio
async def test_rate_limiter_triggers_on_burst(client, authed_client, widget_id):
    """Sending more than max_requests should return 429."""
    # Reset the rate limiter for a clean test
    rate_limiter.reset()

    # Set a low limit for testing
    original_max = rate_limiter.max_requests
    rate_limiter.max_requests = 3

    valid_payload = {
        "widget_id": widget_id,
        "data": {"email": "burst@example.com", "name": "Burst"},
        "page_load_ts": time.time() - 10,
    }

    # First 3 requests should succeed
    for i in range(3):
        resp = await client.post("/submissions/", json=valid_payload)
        assert resp.status_code == 201, f"Request {i+1} should succeed"

    # 4th request should be rate-limited
    resp = await client.post("/submissions/", json=valid_payload)
    assert resp.status_code == 429

    # Restore original limit
    rate_limiter.max_requests = original_max
    rate_limiter.reset()
