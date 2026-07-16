"""Feedback service — thumbs up/down on assistant replies."""

from datetime import datetime

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.logging_config import get_logger
from app.models.conversation import Conversation
from app.models.feedback import Feedback
from app.services.agent_preference_service import rebuild_agent_preference

logger = get_logger(__name__)


def save_feedback(
    db: Session,
    *,
    user_id: int,
    conversation_id: int,
    rating: int,
    reason: str | None = None,
) -> Feedback | None:
    """Upsert feedback: one rating per user per conversation.

    If the user already rated this conversation, overwrite the rating.
    Only accepts ratings on assistant messages (enforced by conversation role check).
    """
    # Validate that the conversation exists and is an assistant message
    conv = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
            Conversation.role == "assistant",
        )
    )
    if conv is None:
        raise ValueError(f"Conversation {conversation_id} not found or is not an assistant message")

    # Upsert: select existing, then insert or update
    existing = db.scalar(
        select(Feedback).where(
            Feedback.user_id == user_id,
            Feedback.conversation_id == conversation_id,
        )
    )
    if rating == 0:
        if existing is not None:
            db.delete(existing)
            rebuild_agent_preference(db, user_id=user_id)
            db.commit()
        return None

    if existing is not None:
        existing.rating = rating
        existing.reason = reason if rating == -1 else None
        existing.created_at = datetime.now().replace(microsecond=0)
        rebuild_agent_preference(db, user_id=user_id)
        db.commit()
        db.refresh(existing)
        logger.info("feedback_updated", user_id=user_id, conversation_id=conversation_id, rating=rating)
        return existing

    feedback = Feedback(
        user_id=user_id,
        conversation_id=conversation_id,
        rating=rating,
        reason=reason if rating == -1 else None,
    )
    db.add(feedback)
    db.flush()
    rebuild_agent_preference(db, user_id=user_id)
    db.commit()
    db.refresh(feedback)
    logger.info("feedback_created", user_id=user_id, conversation_id=conversation_id, rating=rating)
    return feedback


def get_feedback_summary(db: Session, *, user_id: int) -> dict:
    """Aggregated feedback stats plus recent low-rated items."""
    total = db.scalar(
        select(func.count(Feedback.id)).where(Feedback.user_id == user_id)
    ) or 0

    thumbs_up = db.scalar(
        select(func.count(Feedback.id)).where(
            Feedback.user_id == user_id,
            Feedback.rating == 1,
        )
    ) or 0

    thumbs_down = db.scalar(
        select(func.count(Feedback.id)).where(
            Feedback.user_id == user_id,
            Feedback.rating == -1,
        )
    ) or 0

    # Recent low-rated conversations (last 10)
    low_rated_stmt = (
        select(Feedback, Conversation.content)
        .join(Conversation, Feedback.conversation_id == Conversation.id)
        .where(Feedback.user_id == user_id, Feedback.rating == -1)
        .order_by(desc(Feedback.created_at))
        .limit(10)
    )
    recent_low: list[dict] = []
    for fb, content in db.execute(low_rated_stmt).all():
        recent_low.append({
            "id": fb.id,
            "conversation_id": fb.conversation_id,
            "content_preview": content[:100] if content else "",
            "created_at": fb.created_at.isoformat() if fb.created_at else "",
        })

    return {
        "total": total,
        "thumbs_up": thumbs_up,
        "thumbs_down": thumbs_down,
        "recent_low_rated": recent_low,
    }


def analyze_low_ratings(db: Session, *, user_id: int) -> list[dict]:
    """Return recent low-rated conversations for analysis."""
    summary = get_feedback_summary(db, user_id=user_id)
    return summary["recent_low_rated"]
