from sqlalchemy import BigInteger, Boolean, DateTime, Float, Index, SmallInteger, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        Index("idx_user_created", "user_id", "created_at"),
        Index("idx_user_risk", "user_id", "risk_level"),
        Index("idx_user_hour", "user_id", "hour_of_day"),
        Index("idx_user_emotion", "user_id", "emotion"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    emotion: Mapped[str | None] = mapped_column(String(32))
    emotion_score: Mapped[float] = mapped_column(Float, server_default=text("0"))
    risk_level: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    risk_reason: Mapped[str | None] = mapped_column(String(255))
    agent_strategy: Mapped[str | None] = mapped_column(String(32))
    voice_input: Mapped[bool] = mapped_column(Boolean, server_default=text("0"))
    hour_of_day: Mapped[int | None] = mapped_column(SmallInteger)
    created_at: Mapped[object] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
