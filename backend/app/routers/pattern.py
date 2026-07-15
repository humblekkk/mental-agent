from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import success
from app.services.pattern_service import get_patterns, refresh_patterns

router = APIRouter(prefix="/pattern", tags=["pattern"])


@router.get("")
def list_patterns(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(get_patterns(db, user_id=current_user.id))


@router.post("/refresh")
def refresh(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return success(refresh_patterns(db, user_id=current_user.id))
