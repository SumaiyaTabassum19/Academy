"""Add nullable phone verification state to users.

Revision ID: f2a9c8d1b740
Revises: e4b7c21d9a60
"""
from alembic import op
import sqlalchemy as sa

revision = "f2a9c8d1b740"
down_revision = "e4b7c21d9a60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("phone_number_verified", sa.Boolean(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "phone_number_verified")
