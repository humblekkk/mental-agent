"""Style router — expose user style preferences."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import success
from app.services.style_service import get_user_styles, get_user_styles_detailed

router = APIRouter(prefix="/style", tags=["style"])


@router.get("/preferences")
def get_style_preferences(
    current_user: User = Depends(get_current_user),
    limit: int = Query(default=5, ge=1, le=10),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Get the user's top style preferences for display.

    Returns both the injectable phrases and detailed info for the UI.
    """
    styles = get_user_styles_detailed(db, user_id=current_user.id, limit=limit)
    return success({
        "styles": styles,
        "phrase_count": len(styles),
    })
