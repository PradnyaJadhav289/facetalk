"""add virtual keyboard state to keyboard sessions

Revision ID: 7c8f9b1d4e62
Revises: 5535ce563bca
Create Date: 2026-12-29 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "7c8f9b1d4e62"
down_revision: Union[str, Sequence[str], None] = "5535ce563bca"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "keyboard_sessions",
        sa.Column(
            "keyboard_state",
            sa.JSON().with_variant(
                postgresql.JSONB(astext_type=sa.Text()),
                "postgresql"
            ),
            nullable=True
        )
    )


def downgrade() -> None:
    op.drop_column("keyboard_sessions", "keyboard_state")
