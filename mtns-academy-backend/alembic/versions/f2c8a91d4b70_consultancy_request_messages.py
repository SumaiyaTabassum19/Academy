"""Add persisted Consultancy request conversations."""

from alembic import op
import sqlalchemy as sa

revision = "f2c8a91d4b70"
down_revision = "e7f3c91a2b64"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "consultancy_request_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "request_id",
            sa.Integer(),
            sa.ForeignKey("consultancy_requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "sender_user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sender_role", sa.String(length=12), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "sender_role IN ('student','staff')",
            name="ck_consultancy_request_messages_sender_role",
        ),
    )
    op.create_index(
        "ix_consultancy_request_messages_request_created",
        "consultancy_request_messages",
        ["request_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_consultancy_request_messages_request_created",
        table_name="consultancy_request_messages",
    )
    op.drop_table("consultancy_request_messages")
