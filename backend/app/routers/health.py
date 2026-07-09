from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.services.llm_service import llm_client

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {
        "code": 0,
        "message": "success",
        "data": {
            "status": "ok",
            "db": "connected",
            "llm_provider": settings.llm_provider if llm_client.available else None,
        },
    }
