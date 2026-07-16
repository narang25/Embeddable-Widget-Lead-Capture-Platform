import aiosqlite
import os

DATABASE_URL = os.getenv("DATABASE_URL", "leadcapture.db")

async def get_db():
    """Yield an aiosqlite connection for dependency injection."""
    db = await aiosqlite.connect(DATABASE_URL)
    db.row_factory = aiosqlite.Row
    try:
        yield db
    finally:
        await db.close()

async def init_db():
    """Create all tables if they don't exist."""
    async with aiosqlite.connect(DATABASE_URL) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                hashed_password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS widgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                widget_type TEXT NOT NULL DEFAULT 'popup',
                title TEXT NOT NULL DEFAULT 'Subscribe',
                description TEXT DEFAULT '',
                cta_text TEXT NOT NULL DEFAULT 'Submit',
                fields TEXT NOT NULL DEFAULT '["email"]',
                theme_color TEXT NOT NULL DEFAULT '#4F46E5',
                version INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (owner_id) REFERENCES users(id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                widget_id INTEGER NOT NULL,
                data TEXT NOT NULL,
                ip_address TEXT,
                geo_country TEXT,
                geo_city TEXT,
                geo_provider TEXT,
                is_spam INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (widget_id) REFERENCES widgets(id)
            )
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_widgets_owner ON widgets(owner_id)
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_submissions_widget ON submissions(widget_id)
        """)
        await db.commit()
