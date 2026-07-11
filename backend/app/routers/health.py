from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.services.cache_service import cache_service
from app.services.embedding_service import embedding_service
from app.services.llm_service import llm_client
from app.services.vector_store import vector_store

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
            "qdrant": "connected" if vector_store.available else "unavailable",
            "qdrant_count": vector_store.count(),
            "redis": "connected" if cache_service.available else "unavailable",
            "embedding_model": "loaded" if embedding_service.available else "unavailable",
            "llm_provider": settings.llm_provider if llm_client.available else None,
        },
    }
