"""add category and count columns to style_logs

Revision ID: 20260709_0003
Revises: 20260709_0002
Create Date: 2026-07-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260709_0003"
down_revision: Union[str, None] = "20260709_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("style_logs", sa.Column("category", sa.String(32), nullable=True))
    op.add_column("style_logs", sa.Column("count", sa.SmallInteger(), server_default=sa.text("1"), nullable=False))


def downgrade() -> None:
    op.drop_column("style_logs", "count")
    op.drop_column("style_logs", "category")
