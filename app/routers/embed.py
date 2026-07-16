import json
import hashlib
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import FileResponse

import aiosqlite
from app.database import get_db

router = APIRouter(prefix="/embed", tags=["Embed"])


@router.get("/widget.js")
async def serve_widget_script():
    """Serve the embeddable widget JavaScript file with caching headers."""
    return FileResponse(
        "static/widget.js",
        media_type="application/javascript",
        headers={
            "Cache-Control": "public, max-age=3600, s-maxage=86400",
            "Access-Control-Allow-Origin": "*",
        },
    )


@router.get("/{widget_id}/config")
async def serve_widget_config(
    widget_id: int,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Serve widget config JSON — public, CORS-enabled, cached, minimal payload."""
    cursor = await db.execute(
        "SELECT id, widget_type, title, description, cta_text, fields, theme_color, version FROM widgets WHERE id = ?",
        (widget_id,),
    )
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Widget not found")

    config = {
        "id": row["id"],
        "type": row["widget_type"],
        "title": row["title"],
        "description": row["description"] or "",
        "cta": row["cta_text"],
        "fields": json.loads(row["fields"]),
        "color": row["theme_color"],
        "v": row["version"],
    }

    # Generate ETag from version for efficient caching
    etag = hashlib.md5(f"{widget_id}-{row['version']}".encode()).hexdigest()

    content = json.dumps(config, separators=(",", ":"))  # Minimal payload

    return Response(
        content=content,
        media_type="application/json",
        headers={
            "Cache-Control": "public, max-age=300, s-maxage=600",
            "ETag": f'"{etag}"',
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
        },
    )
