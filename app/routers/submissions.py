import json
from fastapi import APIRouter, Depends, HTTPException, Request, status

import aiosqlite
from app.database import get_db
from app.models import SubmissionCreate, SubmissionResponse
from app.middleware.rate_limiter import rate_limiter
from app.middleware.spam_filter import is_spam
from app.services.enrichment import enrich_ip
from app.services.side_effects import run_side_effects

router = APIRouter(prefix="/submissions", tags=["Submissions"])

# Maximum payload size in bytes (50 KB)
MAX_PAYLOAD_SIZE = 50_000


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_submission(
    request: Request,
    submission_in: SubmissionCreate,
    db: aiosqlite.Connection = Depends(get_db),
):
    """
    Public, unauthenticated submission endpoint.
    Pipeline: validate → rate-limit → spam-filter → enrich → store → side-effects.
    """
    # ── 1. Payload size check ──
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_PAYLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Payload too large",
        )

    # ── 2. Widget existence check ──
    cursor = await db.execute(
        "SELECT id, name FROM widgets WHERE id = ?", (submission_in.widget_id,)
    )
    widget = await cursor.fetchone()
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")

    # ── 3. Validate required fields (check that submitted data contains expected keys) ──
    widget_cursor = await db.execute("SELECT fields FROM widgets WHERE id = ?", (submission_in.widget_id,))
    widget_row = await widget_cursor.fetchone()
    required_fields = json.loads(widget_row["fields"])

    for field in required_fields:
        value = submission_in.data.get(field)
        if not value or not str(value).strip():
            raise HTTPException(
                status_code=400,
                detail=f"Missing or empty required field: {field}",
            )

    # ── 4. Validate field lengths ──
    for key, value in submission_in.data.items():
        if isinstance(value, str) and len(value) > 500:
            raise HTTPException(
                status_code=400,
                detail=f"Field '{key}' exceeds maximum length of 500 characters",
            )

    # ── 5. Rate limiting ──
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{submission_in.widget_id}"
    if rate_limiter.is_rate_limited(rate_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many submissions. Please try again later.",
        )

    # ── 6. Spam filtering ──
    spam_detected = is_spam(
        honeypot=submission_in.honeypot,
        page_load_ts=submission_in.page_load_ts,
        data=submission_in.data,
    )

    # ── 7. IP → Geo enrichment (with fallback chain) ──
    geo = await enrich_ip(client_ip)

    # ── 8. Store the submission ──
    cursor = await db.execute(
        """INSERT INTO submissions
           (widget_id, data, ip_address, geo_country, geo_city, geo_provider, is_spam)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            submission_in.widget_id,
            json.dumps(submission_in.data),
            client_ip,
            geo.get("country"),
            geo.get("city"),
            geo.get("provider"),
            1 if spam_detected else 0,
        ),
    )
    await db.commit()

    # ── 9. Safe side effects (fire-and-forget; failure does NOT affect the 201) ──
    await run_side_effects(submission_in.data, widget["name"])

    return {"id": cursor.lastrowid, "status": "received", "spam": spam_detected}
