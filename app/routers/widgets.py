import json
from fastapi import APIRouter, Depends, HTTPException, status, Request

import aiosqlite
from app.database import get_db
from app.auth import get_current_user
from app.models import WidgetCreate, WidgetUpdate, WidgetResponse

router = APIRouter(prefix="/widgets", tags=["Widgets"])


@router.post("/", response_model=WidgetResponse, status_code=status.HTTP_201_CREATED)
async def create_widget(
    widget_in: WidgetCreate,
    user=Depends(get_current_user),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Create a new widget for the authenticated user."""
    cursor = await db.execute(
        """INSERT INTO widgets (owner_id, name, widget_type, title, description, cta_text, fields, theme_color)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            user["id"], widget_in.name, widget_in.widget_type,
            widget_in.title, widget_in.description, widget_in.cta_text,
            json.dumps(widget_in.fields), widget_in.theme_color,
        ),
    )
    await db.commit()
    row_cursor = await db.execute("SELECT * FROM widgets WHERE id = ?", (cursor.lastrowid,))
    row = await row_cursor.fetchone()
    return WidgetResponse.from_row(row)


@router.get("/", response_model=list[WidgetResponse])
async def list_widgets(
    user=Depends(get_current_user),
    db: aiosqlite.Connection = Depends(get_db),
):
    """List all widgets owned by the authenticated user (tenant-isolated)."""
    cursor = await db.execute("SELECT * FROM widgets WHERE owner_id = ?", (user["id"],))
    rows = await cursor.fetchall()
    return [WidgetResponse.from_row(r) for r in rows]


@router.get("/{widget_id}", response_model=WidgetResponse)
async def get_widget(
    widget_id: int,
    user=Depends(get_current_user),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Get a single widget by ID (owner check)."""
    cursor = await db.execute("SELECT * FROM widgets WHERE id = ? AND owner_id = ?", (widget_id, user["id"]))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Widget not found")
    return WidgetResponse.from_row(row)


@router.put("/{widget_id}", response_model=WidgetResponse)
async def update_widget(
    widget_id: int,
    widget_in: WidgetUpdate,
    user=Depends(get_current_user),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Update a widget (owner check, version bumped)."""
    cursor = await db.execute("SELECT * FROM widgets WHERE id = ? AND owner_id = ?", (widget_id, user["id"]))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Widget not found")

    updates = {}
    if widget_in.name is not None:
        updates["name"] = widget_in.name.strip()
    if widget_in.title is not None:
        updates["title"] = widget_in.title
    if widget_in.description is not None:
        updates["description"] = widget_in.description
    if widget_in.cta_text is not None:
        updates["cta_text"] = widget_in.cta_text
    if widget_in.fields is not None:
        updates["fields"] = json.dumps(widget_in.fields)
    if widget_in.theme_color is not None:
        updates["theme_color"] = widget_in.theme_color

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    updates["version"] = row["version"] + 1
    updates["updated_at"] = "datetime('now')"

    set_clause = ", ".join(f"{k} = ?" for k in updates if k != "updated_at")
    set_clause += ", updated_at = datetime('now')"
    values = [v for k, v in updates.items() if k != "updated_at"]

    await db.execute(
        f"UPDATE widgets SET {set_clause} WHERE id = ?",
        (*values, widget_id),
    )
    await db.commit()

    cursor = await db.execute("SELECT * FROM widgets WHERE id = ?", (widget_id,))
    row = await cursor.fetchone()
    return WidgetResponse.from_row(row)


@router.delete("/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_widget(
    widget_id: int,
    user=Depends(get_current_user),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Delete a widget (owner check)."""
    cursor = await db.execute("SELECT id FROM widgets WHERE id = ? AND owner_id = ?", (widget_id, user["id"]))
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="Widget not found")

    await db.execute("DELETE FROM submissions WHERE widget_id = ?", (widget_id,))
    await db.execute("DELETE FROM widgets WHERE id = ?", (widget_id,))
    await db.commit()


@router.get("/{widget_id}/snippet")
async def get_snippet(
    widget_id: int,
    request: Request,
    user=Depends(get_current_user),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Generate the embed snippet for a widget."""
    cursor = await db.execute("SELECT id FROM widgets WHERE id = ? AND owner_id = ?", (widget_id, user["id"]))
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="Widget not found")

    base_url = str(request.base_url).rstrip("/")
    snippet = f'<script src="{base_url}/embed/widget.js" data-widget-id="{widget_id}"></script>'
    return {"snippet": snippet}
