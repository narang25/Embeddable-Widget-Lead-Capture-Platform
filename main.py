from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import auth_router, widgets, embed, submissions, dashboard


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the database on startup."""
    await init_db()
    yield


app = FastAPI(
    title="Lead Capture Platform",
    version="1.0",
    description="Embeddable widget & lead-capture platform with CORS, enrichment, spam filtering, and dashboarding.",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────
# Allow any origin for the public embed/submission endpoints.
# In production, you would restrict this to known customer domains.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["ETag"],
)

# ── Routers ───────────────────────────────────────────
app.include_router(auth_router.router)
app.include_router(widgets.router)
app.include_router(embed.router)
app.include_router(submissions.router)
app.include_router(dashboard.router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "name": "Lead Capture Platform",
        "version": "1.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["Root"])
async def health():
    return {"status": "ok"}
