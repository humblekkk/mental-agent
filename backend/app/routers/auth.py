from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.limiter import limiter
from app.models.user import User
from app.schemas.auth import LoginRequest, ProfileUpdateRequest, RegisterRequest
from app.schemas.common import success
from app.services.auth_service import (
    create_user,
    get_user_by_username,
    serialize_user,
    update_profile,
    verify_password,
)


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register")
@limiter.limit("5/minute")
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)) -> dict[str, object]:
    existing = get_user_by_username(db, payload.username)
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")
    user = create_user(db, username=payload.username, password=payload.password, nickname=payload.nickname)
    return success(serialize_user(user))


@router.post("/login")
@limiter.limit("10/minute")
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)) -> dict[str, object]:
    user = get_user_by_username(db, payload.username)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    return success(serialize_user(user))


@router.put("/profile")
def update_user_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Update the current user's nickname and/or avatar URL."""
    updated = update_profile(
        db,
        user=current_user,
        nickname=payload.nickname,
        avatar_url=payload.avatar_url,
    )
    return success(serialize_user(updated))
