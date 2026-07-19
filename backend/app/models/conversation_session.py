"""Persisted bounded state for a user's ongoing companion conversation."""

from sqlalchemy import BigInteger, DateTime, Integer, JSON, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ConversationSession(Base):
    __tablename__ = "conversation_sessions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    current_topic: Mapped[str] = mapped_column(String(32), server_default="daily")
    conversation_stage: Mapped[str] = mapped_column(String(32), server_default="opening")
    turn_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    consecutive_question_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    turns: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    topics: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    recent_strategies: Mapped[list[str]] = mapped_column(JSON, default=list)
    last_active: Mapped[object] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[object] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
