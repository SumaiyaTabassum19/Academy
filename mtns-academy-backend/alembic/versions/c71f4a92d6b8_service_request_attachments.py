"""Add private attachment metadata to service requests."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c71f4a92d6b8"
down_revision = "e8ec41d74b2b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "it_service_requests",
        sa.Column("attachments", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'[]'::jsonb")),
    )
    op.add_column(
        "rd_service_requests",
        sa.Column("attachments", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'[]'::jsonb")),
    )


def downgrade() -> None:
    op.drop_column("rd_service_requests", "attachments")
    op.drop_column("it_service_requests", "attachments")
