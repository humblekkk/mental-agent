from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session
from slowapi.errors import RateLimitExceeded  # noqa: F401 — referenced by limiter

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.limiter import limiter
from app.models.user import User
from app.schemas.common import success
from app.schemas.feedback import FeedbackCreate
from app.services.feedback_service import get_feedback_summary, save_feedback

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("")
@limiter.limit("30/minute")
def submit_feedback(
    request: Request,
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    try:
        feedback = save_feedback(
            db,
            user_id=current_user.id,
            conversation_id=payload.conversation_id,
            rating=payload.rating,
        )
    except ValueError as exc:
        return {
            "code": 400,
            "message": str(exc),
            "data": None,
        }
    return success({
        "id": feedback.id,
        "user_id": feedback.user_id,
        "conversation_id": feedback.conversation_id,
        "rating": feedback.rating,
        "created_at": feedback.created_at.isoformat() if feedback.created_at else "",
    })


@router.get("/summary")
def feedback_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(get_feedback_summary(db, user_id=current_user.id))
