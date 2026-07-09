"""init tables

Revision ID: 20260612_0001
Revises:
Create Date: 2026-06-12
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260612_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("nickname", sa.String(length=64), nullable=True),
        sa.Column("avatar_url", sa.String(length=512), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("idx_username", "users", ["username"])

    op.create_table(
        "conversations",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("emotion", sa.String(length=32), nullable=True),
        sa.Column("emotion_score", sa.Float(), server_default=sa.text("0"), nullable=False),
        sa.Column("risk_level", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("risk_reason", sa.String(length=255), nullable=True),
        sa.Column("voice_input", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("hour_of_day", sa.SmallInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("idx_user_created", "conversations", ["user_id", "created_at"])
    op.create_index("idx_user_risk", "conversations", ["user_id", "risk_level"])
    op.create_index("idx_user_hour", "conversations", ["user_id", "hour_of_day"])
    op.create_index("idx_user_emotion", "conversations", ["user_id", "emotion"])

    op.create_table(
        "memories",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("type", sa.String(length=32), nullable=False),
        sa.Column("content", sa.String(length=512), nullable=False),
        sa.Column("note", sa.String(length=1024), nullable=True),
        sa.Column("importance", sa.SmallInteger(), server_default=sa.text("1"), nullable=False),
        sa.Column("source_conversation_id", sa.BigInteger(), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("idx_user_type", "memories", ["user_id", "type"])
    op.create_index("idx_user_deleted", "memories", ["user_id", "is_deleted"])
    op.create_index("idx_user_importance", "memories", ["user_id", "importance"])
    op.create_index("ft_memory_content", "memories", ["content"], mysql_prefix="FULLTEXT")

    op.create_table(
        "emotion_patterns",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("pattern_type", sa.String(length=32), nullable=False),
        sa.Column("description", sa.String(length=512), nullable=False),
        sa.Column("confidence", sa.Float(), server_default=sa.text("0"), nullable=False),
        sa.Column("sample_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("idx_user_pattern", "emotion_patterns", ["user_id", "pattern_type"])
    op.create_index("idx_user_confidence", "emotion_patterns", ["user_id", "confidence"])

    op.create_table(
        "style_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("phrase", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("idx_user_created", "style_logs", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("idx_user_created", table_name="style_logs")
    op.drop_table("style_logs")

    op.drop_index("idx_user_confidence", table_name="emotion_patterns")
    op.drop_index("idx_user_pattern", table_name="emotion_patterns")
    op.drop_table("emotion_patterns")

    op.drop_index("ft_memory_content", table_name="memories")
    op.drop_index("idx_user_importance", table_name="memories")
    op.drop_index("idx_user_deleted", table_name="memories")
    op.drop_index("idx_user_type", table_name="memories")
    op.drop_table("memories")

    op.drop_index("idx_user_emotion", table_name="conversations")
    op.drop_index("idx_user_hour", table_name="conversations")
    op.drop_index("idx_user_risk", table_name="conversations")
    op.drop_index("idx_user_created", table_name="conversations")
    op.drop_table("conversations")

    op.drop_index("idx_username", table_name="users")
    op.drop_table("users")
