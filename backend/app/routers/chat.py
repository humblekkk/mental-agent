from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.limiter import limiter
from app.models.user import User
from app.schemas.chat import ChatRequest
from app.schemas.common import success
from app.services.chat_service import create_chat_turn, list_chat_history

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("")
@limiter.limit("30/minute")
def chat(
    request: Request,
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    data = create_chat_turn(
        db,
        user_id=current_user.id,
        message=payload.message,
        voice_input=payload.voice_input,
        audio_data=payload.audio_data,
    )
    return success(data)


@router.get("/history")
def history(
    current_user: User = Depends(get_current_user),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success({"items": list_chat_history(db, user_id=current_user.id, limit=limit)})
