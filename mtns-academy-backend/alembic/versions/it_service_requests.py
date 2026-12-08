"""Create IT service project requests.

Revision ID: a81f9c2d6e40
Revises: 7d7c294fa04b
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a81f9c2d6e40"
down_revision: Union[str, Sequence[str], None] = "7d7c294fa04b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "it_service_requests",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "uuid",
            sa.UUID(),
            server_default=sa.text("uuid_generate_v7()"),
            nullable=False,
            unique=True,
        ),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("service_slug", sa.String(length=80), nullable=False),
        sa.Column("project_title", sa.String(length=200), nullable=True),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("budget", sa.String(length=40), nullable=True),
        sa.Column("timeline", sa.String(length=30), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="received", nullable=False),
        sa.Column("admin_note", sa.Text(), nullable=True),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("status_changed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('received', 'reviewing', 'contacted', 'quoted', "
            "'in_progress', 'completed', 'rejected')",
            name="ck_it_service_request_status",
        ),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index(
        "ix_it_service_requests_status_created",
        "it_service_requests",
        ["status", "created_at"],
    )
    op.create_index("ix_it_service_requests_service_slug", "it_service_requests", ["service_slug"])
    op.create_index("ix_it_service_requests_email", "it_service_requests", ["email"])


def downgrade() -> None:
    op.drop_index("ix_it_service_requests_email", table_name="it_service_requests")
    op.drop_index("ix_it_service_requests_service_slug", table_name="it_service_requests")
    op.drop_index("ix_it_service_requests_status_created", table_name="it_service_requests")
    op.drop_table("it_service_requests")
