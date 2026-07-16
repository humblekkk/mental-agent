"""Build stable Agent preferences from explicit user feedback."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent_preference import AgentPreference
from app.models.conversation import Conversation
from app.models.feedback import Feedback

DEFAULTS = {
    "preferred_length": "balanced",
    "advice_tendency": "balanced",
    "question_frequency": "balanced",
    "memory_reference": "subtle",
    "variation_level": "balanced",
}


def get_or_create_agent_preference(db: Session, *, user_id: int) -> AgentPreference:
    preference = db.scalar(select(AgentPreference).where(AgentPreference.user_id == user_id))
    if preference is None:
        preference = AgentPreference(
            user_id=user_id,
            learning_started_at=datetime(1970, 1, 1),
            strategy_weights={},
        )
        db.add(preference)
        db.flush()
    return preference


def rebuild_agent_preference(db: Session, *, user_id: int) -> AgentPreference:
    preference = get_or_create_agent_preference(db, user_id=user_id)
    for field, value in DEFAULTS.items():
        setattr(preference, field, value)

    weights: dict[str, float] = {}
    positive_count = 0
    negative_count = 0
    positive_lengths: list[int] = []
    stmt = (
        select(Feedback, Conversation)
        .join(Conversation, Feedback.conversation_id == Conversation.id)
        .where(
            Feedback.user_id == user_id,
            Feedback.created_at >= preference.learning_started_at,
        )
        .order_by(Feedback.created_at)
    )
    for feedback, conversation in db.execute(stmt).all():
        strategy = conversation.agent_strategy
        if feedback.rating == 1:
            positive_count += 1
            positive_lengths.append(len(conversation.content or ""))
            if strategy:
                weights[strategy] = min(1.0, weights.get(strategy, 0.0) + 0.1)
            continue

        if feedback.rating != -1:
            continue
        negative_count += 1
        if strategy:
            weights[strategy] = max(-1.0, weights.get(strategy, 0.0) - 0.2)
        if feedback.reason == "too_preachy":
            preference.advice_tendency = "ask_first"
        elif feedback.reason == "too_template":
            preference.variation_level = "high"
        elif feedback.reason == "too_many_questions":
            preference.question_frequency = "low"
        elif feedback.reason == "memory_not_wanted":
            preference.memory_reference = "none"
        elif feedback.reason == "too_long":
            preference.preferred_length = "short"

    if positive_lengths and preference.preferred_length == "balanced":
        average_length = sum(positive_lengths) / len(positive_lengths)
        if average_length <= 80:
            preference.preferred_length = "short"
        elif average_length >= 220:
            preference.preferred_length = "long"

    preference.strategy_weights = {key: round(value, 2) for key, value in weights.items()}
    preference.positive_feedback_count = positive_count
    preference.negative_feedback_count = negative_count
    preference.updated_at = datetime.now()
    db.flush()
    return preference


def reset_agent_preference(db: Session, *, user_id: int) -> AgentPreference:
    preference = get_or_create_agent_preference(db, user_id=user_id)
    preference.learning_started_at = datetime.now().replace(microsecond=0)
    for field, value in DEFAULTS.items():
        setattr(preference, field, value)
    preference.strategy_weights = {}
    preference.positive_feedback_count = 0
    preference.negative_feedback_count = 0
    preference.updated_at = datetime.now()
    db.commit()
    db.refresh(preference)
    return preference


def serialize_agent_preference(preference: AgentPreference) -> dict[str, object]:
    return {
        "preferred_length": preference.preferred_length,
        "advice_tendency": preference.advice_tendency,
        "question_frequency": preference.question_frequency,
        "memory_reference": preference.memory_reference,
        "variation_level": preference.variation_level,
        "strategy_weights": preference.strategy_weights or {},
        "positive_feedback_count": preference.positive_feedback_count,
        "negative_feedback_count": preference.negative_feedback_count,
        "updated_at": preference.updated_at.isoformat() if preference.updated_at else "",
    }
