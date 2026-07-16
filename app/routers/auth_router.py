from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

import aiosqlite
from app.database import get_db
from app.auth import hash_password, verify_password, create_access_token
from app.models import UserCreate, UserResponse, Token

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: aiosqlite.Connection = Depends(get_db)):
    """Register a new user account."""
    # Check if username or email already exists
    cursor = await db.execute(
        "SELECT id FROM users WHERE username = ? OR email = ?",
        (user_in.username, user_in.email),
    )
    if await cursor.fetchone():
        raise HTTPException(status_code=400, detail="Username or email already registered")

    hashed = hash_password(user_in.password)
    cursor = await db.execute(
        "INSERT INTO users (username, email, hashed_password) VALUES (?, ?, ?)",
        (user_in.username, user_in.email, hashed),
    )
    await db.commit()
    return UserResponse(id=cursor.lastrowid, username=user_in.username, email=user_in.email)


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Login and receive a JWT access token."""
    cursor = await db.execute(
        "SELECT * FROM users WHERE username = ?", (form_data.username,)
    )
    user = await cursor.fetchone()

    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    token = create_access_token(data={"sub": str(user["id"])})
    return Token(access_token=token)
