from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
import json


# ── Auth ──────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Widgets ───────────────────────────────────────────

class WidgetCreate(BaseModel):
    name: str
    widget_type: str = "popup"
    title: str = "Subscribe"
    description: str = ""
    cta_text: str = "Submit"
    fields: list[str] = ["email"]
    theme_color: str = "#4F46E5"

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Widget name cannot be empty")
        return v.strip()

    @field_validator("fields")
    @classmethod
    def fields_not_empty(cls, v):
        if not v:
            raise ValueError("At least one field is required")
        return v

class WidgetUpdate(BaseModel):
    name: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    cta_text: Optional[str] = None
    fields: Optional[list[str]] = None
    theme_color: Optional[str] = None

class WidgetResponse(BaseModel):
    id: int
    owner_id: int
    name: str
    widget_type: str
    title: str
    description: str
    cta_text: str
    fields: list[str]
    theme_color: str
    version: int
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row):
        return cls(
            id=row["id"],
            owner_id=row["owner_id"],
            name=row["name"],
            widget_type=row["widget_type"],
            title=row["title"],
            description=row["description"] or "",
            cta_text=row["cta_text"],
            fields=json.loads(row["fields"]),
            theme_color=row["theme_color"],
            version=row["version"],
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )


# ── Submissions ───────────────────────────────────────

class SubmissionCreate(BaseModel):
    widget_id: int
    data: dict
    honeypot: Optional[str] = None  # Hidden honeypot field
    page_load_ts: Optional[float] = None  # Timestamp when page loaded (for bot speed check)

    @field_validator("data")
    @classmethod
    def data_not_empty(cls, v):
        if not v:
            raise ValueError("Submission data cannot be empty")
        return v

class SubmissionResponse(BaseModel):
    id: int
    widget_id: int
    data: dict
    ip_address: Optional[str]
    geo_country: Optional[str]
    geo_city: Optional[str]
    geo_provider: Optional[str]
    is_spam: bool
    created_at: str

    @classmethod
    def from_row(cls, row):
        return cls(
            id=row["id"],
            widget_id=row["widget_id"],
            data=json.loads(row["data"]),
            ip_address=row["ip_address"],
            geo_country=row["geo_country"],
            geo_city=row["geo_city"],
            geo_provider=row["geo_provider"],
            is_spam=bool(row["is_spam"]),
            created_at=str(row["created_at"]),
        )

class DashboardStats(BaseModel):
    total_submissions: int
    submissions_today: int
    spam_blocked: int
    top_countries: list[dict]
