"""Add verification email status and communication history to IT/R&D requests."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "e7b2c4d6a8f0"
down_revision = "c8d1f2a9b740"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("it_service_requests", "rd_service_requests"):
        op.add_column(table, sa.Column("verification_email_sent_at", sa.DateTime(timezone=True), nullable=True))
        op.add_column(table, sa.Column("verification_email_channel", sa.String(length=20), nullable=True))
        op.add_column(
            table,
            sa.Column(
                "communication_history",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'[]'::jsonb"),
            ),
        )


def downgrade() -> None:
    for table in ("rd_service_requests", "it_service_requests"):
        op.drop_column(table, "communication_history")
        op.drop_column(table, "verification_email_channel")
        op.drop_column(table, "verification_email_sent_at")
