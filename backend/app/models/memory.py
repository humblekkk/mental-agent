from sqlalchemy import BigInteger, Boolean, DateTime, Index, Integer, SmallInteger, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Memory(Base):
    __tablename__ = "memories"
    __table_args__ = (
        Index("idx_user_type", "user_id", "type"),
        Index("idx_user_deleted", "user_id", "is_deleted"),
        Index("idx_user_importance", "user_id", "importance"),
        Index("ft_memory_content", "content", mysql_prefix="FULLTEXT"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(String(512), nullable=False)
    note: Mapped[str | None] = mapped_column(String(1024))
    importance: Mapped[int] = mapped_column(SmallInteger, server_default=text("1"))
    source_conversation_id: Mapped[int | None] = mapped_column(BigInteger)
    embedding: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_accessed_at: Mapped[object | None] = mapped_column(DateTime, nullable=True)
    access_count: Mapped[int] = mapped_column(
        Integer,
        server_default=text("0"),
        nullable=False,
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, server_default=text("0"))
    created_at: Mapped[object] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[object] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
    )
