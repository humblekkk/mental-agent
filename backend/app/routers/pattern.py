from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.common import success
from app.services.pattern_service import get_patterns, refresh_patterns

router = APIRouter(prefix="/pattern", tags=["pattern"])


@router.get("")
def list_patterns(
    user_id: int = Query(default=1),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(get_patterns(db, user_id=user_id))


@router.post("/refresh")
def refresh(
    user_id: int = Query(default=1),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(refresh_patterns(db, user_id=user_id))
