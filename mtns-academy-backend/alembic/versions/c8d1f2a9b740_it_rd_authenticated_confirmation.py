"""Require authenticated IT/R&D requests and track confirmation delivery.

Revision ID: c8d1f2a9b740
Revises: f2a9c8d1b740
"""
from alembic import op
import sqlalchemy as sa

revision = "c8d1f2a9b740"
down_revision = "f2a9c8d1b740"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("it_service_requests", "rd_service_requests"):
        op.add_column(
            table,
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
        )
        op.add_column(
            table,
            sa.Column("confirmation_sent_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.add_column(
            table,
            sa.Column("confirmation_channel", sa.String(length=20), nullable=True),
        )


def downgrade() -> None:
    for table in ("rd_service_requests", "it_service_requests"):
        op.drop_column(table, "confirmation_channel")
        op.drop_column(table, "confirmation_sent_at")
        op.drop_column(table, "user_id")