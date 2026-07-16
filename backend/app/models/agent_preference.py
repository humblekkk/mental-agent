"""Learned companion Agent preferences for one user."""

from sqlalchemy import BigInteger, DateTime, Integer, JSON, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AgentPreference(Base):
    __tablename__ = "agent_preferences"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    preferred_length: Mapped[str] = mapped_column(String(16), server_default="balanced")
    advice_tendency: Mapped[str] = mapped_column(String(16), server_default="balanced")
    question_frequency: Mapped[str] = mapped_column(String(16), server_default="balanced")
    memory_reference: Mapped[str] = mapped_column(String(16), server_default="subtle")
    variation_level: Mapped[str] = mapped_column(String(16), server_default="balanced")
    strategy_weights: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    positive_feedback_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    negative_feedback_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    learning_started_at: Mapped[object] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[object] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
