"""Shared test fixtures and helpers."""
import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

# Use a file-based test database so all connections share the same schema
TEST_DB = os.path.join(os.path.dirname(__file__), "test.db")
os.environ["DATABASE_URL"] = TEST_DB

from main import app
from app.database import init_db


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    """Create a fresh database before each test."""
    # Remove old test DB if exists
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    await init_db()
    yield
    # Cleanup after test
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


@pytest_asyncio.fixture
async def client():
    """Provide an async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest_asyncio.fixture
async def authed_client(client: AsyncClient):
    """Provide an authenticated test client (registers + logs in + sets auth header)."""
    # Register
    await client.post("/auth/register", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123",
    })
    # Login
    resp = await client.post("/auth/login", data={
        "username": "testuser",
        "password": "testpass123",
    })
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest_asyncio.fixture
async def widget_id(authed_client: AsyncClient):
    """Create a widget and return its ID."""
    resp = await authed_client.post("/widgets/", json={
        "name": "Test Widget",
        "title": "Subscribe to our newsletter",
        "fields": ["email", "name"],
    })
    return resp.json()["id"]
