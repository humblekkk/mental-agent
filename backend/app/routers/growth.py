from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import success
from app.services.growth_service import get_growth_summary, get_emotion_trend

router = APIRouter(prefix="/growth", tags=["growth"])


@router.get("/summary")
def growth_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(get_growth_summary(db, user_id=current_user.id))


@router.get("/emotion-trend")
def emotion_trend(
    current_user: User = Depends(get_current_user),
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(get_emotion_trend(db, user_id=current_user.id, days=days))
