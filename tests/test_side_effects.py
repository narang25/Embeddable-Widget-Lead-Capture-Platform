"""Test that a failed side effect does NOT fail the submission."""
import time
import pytest
from app.services import side_effects
from app.middleware.rate_limiter import rate_limiter


@pytest.mark.asyncio
async def test_submission_succeeds_when_side_effect_fails(client, authed_client, widget_id):
    """Even if email/webhook fails, the submission should still return 201."""
    rate_limiter.reset()

    # Simulate side effect failure
    side_effects.SIDE_EFFECT_SHOULD_FAIL = True

    resp = await client.post("/submissions/", json={
        "widget_id": widget_id,
        "data": {"email": "user@example.com", "name": "Test User"},
        "page_load_ts": time.time() - 10,
    })

    # The submission MUST succeed even though side effects failed
    assert resp.status_code == 201
    assert resp.json()["status"] == "received"

    # Cleanup
    side_effects.SIDE_EFFECT_SHOULD_FAIL = False
