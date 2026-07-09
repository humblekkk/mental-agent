from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.common import success
from app.services.growth_service import get_growth_summary, get_emotion_trend

router = APIRouter(prefix="/growth", tags=["growth"])


@router.get("/summary")
def growth_summary(
    user_id: int = Query(default=1),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(get_growth_summary(db, user_id=user_id))


@router.get("/emotion-trend")
def emotion_trend(
    user_id: int = Query(default=1),
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(get_emotion_trend(db, user_id=user_id, days=days))
