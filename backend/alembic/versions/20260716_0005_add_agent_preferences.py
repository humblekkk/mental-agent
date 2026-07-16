"""Add feedback-driven Agent preferences.

Revision ID: 20260716_0005
Revises: 20260711_0004
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260716_0005"
down_revision: str | None = "20260711_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("conversations", sa.Column("agent_strategy", sa.String(length=32), nullable=True))
    op.add_column("feedbacks", sa.Column("reason", sa.String(length=32), nullable=True))
    op.create_table(
        "agent_preferences",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("preferred_length", sa.String(length=16), server_default="balanced", nullable=False),
        sa.Column("advice_tendency", sa.String(length=16), server_default="balanced", nullable=False),
        sa.Column("question_frequency", sa.String(length=16), server_default="balanced", nullable=False),
        sa.Column("memory_reference", sa.String(length=16), server_default="subtle", nullable=False),
        sa.Column("variation_level", sa.String(length=16), server_default="balanced", nullable=False),
        sa.Column("strategy_weights", sa.JSON(), nullable=True),
        sa.Column("positive_feedback_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("negative_feedback_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("learning_started_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_agent_preferences_user_id", "agent_preferences", ["user_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_agent_preferences_user_id", table_name="agent_preferences")
    op.drop_table("agent_preferences")
    op.drop_column("feedbacks", "reason")
    op.drop_column("conversations", "agent_strategy")
