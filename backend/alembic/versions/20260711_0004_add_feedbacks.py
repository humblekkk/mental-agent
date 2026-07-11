"""add feedbacks table

Revision ID: 20260711_0004
Revises: 78c735ee3586
Create Date: 2026-07-11
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260711_0004"
down_revision: Union[str, None] = "78c735ee3586"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "feedbacks",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "conversation_id",
            sa.BigInteger(),
            sa.ForeignKey("conversations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("idx_feedback_user_conv", "feedbacks", ["user_id", "conversation_id"], unique=True)
    op.create_index("idx_feedback_user", "feedbacks", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("idx_feedback_user")
    op.drop_index("idx_feedback_user_conv")
    op.drop_table("feedbacks")
