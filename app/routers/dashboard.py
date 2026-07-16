import json
from fastapi import APIRouter, Depends, HTTPException

import aiosqlite
from app.database import get_db
from app.auth import get_current_user
from app.models import SubmissionResponse, DashboardStats

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/widgets/{widget_id}/submissions", response_model=list[SubmissionResponse])
async def list_submissions(
    widget_id: int,
    user=Depends(get_current_user),
    db: aiosqlite.Connection = Depends(get_db),
):
    """List all submissions for a widget (authenticated, tenant-isolated)."""
    # Verify ownership
    cursor = await db.execute(
        "SELECT id FROM widgets WHERE id = ? AND owner_id = ?", (widget_id, user["id"])
    )
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="Widget not found")

    cursor = await db.execute(
        "SELECT * FROM submissions WHERE widget_id = ? ORDER BY created_at DESC",
        (widget_id,),
    )
    rows = await cursor.fetchall()
    return [SubmissionResponse.from_row(r) for r in rows]


@router.get("/widgets/{widget_id}/stats", response_model=DashboardStats)
async def get_stats(
    widget_id: int,
    user=Depends(get_current_user),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Get aggregated stats for a widget (authenticated, tenant-isolated)."""
    # Verify ownership
    cursor = await db.execute(
        "SELECT id FROM widgets WHERE id = ? AND owner_id = ?", (widget_id, user["id"])
    )
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="Widget not found")

    # Total submissions
    cursor = await db.execute(
        "SELECT COUNT(*) as cnt FROM submissions WHERE widget_id = ?", (widget_id,)
    )
    total = (await cursor.fetchone())["cnt"]

    # Submissions today
    cursor = await db.execute(
        "SELECT COUNT(*) as cnt FROM submissions WHERE widget_id = ? AND date(created_at) = date('now')",
        (widget_id,),
    )
    today = (await cursor.fetchone())["cnt"]

    # Spam blocked
    cursor = await db.execute(
        "SELECT COUNT(*) as cnt FROM submissions WHERE widget_id = ? AND is_spam = 1",
        (widget_id,),
    )
    spam = (await cursor.fetchone())["cnt"]

    # Top countries
    cursor = await db.execute(
        """SELECT geo_country, COUNT(*) as cnt
           FROM submissions
           WHERE widget_id = ? AND geo_country IS NOT NULL
           GROUP BY geo_country
           ORDER BY cnt DESC
           LIMIT 5""",
        (widget_id,),
    )
    countries = [{"country": r["geo_country"], "count": r["cnt"]} for r in await cursor.fetchall()]

    return DashboardStats(
        total_submissions=total,
        submissions_today=today,
        spam_blocked=spam,
        top_countries=countries,
    )
