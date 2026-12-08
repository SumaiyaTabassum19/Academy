"""Add counseling booking conversations.

Revision ID: e4b7c21d9a60
Revises: d8a1f4c9b620
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "e4b7c21d9a60"
down_revision = "d8a1f4c9b620"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "counseling_booking_messages",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column(
            "uuid",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("uuid_generate_v7()"),
        ),
        sa.Column(
            "booking_id",
            sa.Integer(),
            sa.ForeignKey("counseling_bookings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "sender_user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("sender_role", sa.String(length=20), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("uuid", name="uq_counseling_booking_messages_uuid"),
    )
    op.create_index(
        "ix_counseling_booking_messages_booking_created",
        "counseling_booking_messages",
        ["booking_id", "created_at"],
    )
    op.create_index(
        "ix_counseling_booking_messages_sender",
        "counseling_booking_messages",
        ["sender_user_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_counseling_booking_messages_sender",
        table_name="counseling_booking_messages",
    )
    op.drop_index(
        "ix_counseling_booking_messages_booking_created",
        table_name="counseling_booking_messages",
    )
    op.drop_table("counseling_booking_messages")
