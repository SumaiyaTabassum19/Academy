"""Add Consultancy service catalog and student requests."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "c82f6a91d4e0"
down_revision = "c71f4a92d6b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "consultancy_services",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "uuid", postgresql.UUID(as_uuid=True), nullable=False,
            server_default=sa.text("uuid_generate_v7()"),
        ),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("slug", sa.String(180), nullable=False),
        sa.Column("category", sa.String(100), nullable=False, server_default="General"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index(
        "ix_consultancy_services_active_sort",
        "consultancy_services", ["is_active", "sort_order"],
    )

    op.create_table(
        "consultancy_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "uuid", postgresql.UUID(as_uuid=True), nullable=False,
            server_default=sa.text("uuid_generate_v7()"),
        ),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("service_id", sa.Integer(), nullable=False),
        sa.Column("assigned_consultant_profile_id", sa.Integer(), nullable=True),
        sa.Column("subject", sa.String(240), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("target_country", sa.String(120), nullable=True),
        sa.Column("target_university", sa.String(180), nullable=True),
        sa.Column("preferred_timeline", sa.String(120), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="submitted"),
        sa.Column("admin_note", sa.Text(), nullable=True),
        sa.Column("status_changed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column("history", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('submitted','reviewing','assigned','awaiting_student','in_progress','completed','rejected','cancelled')",
            name="ck_consultancy_requests_status",
        ),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["service_id"], ["consultancy_services.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["assigned_consultant_profile_id"], ["instructor_profiles.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("uuid"),
    )
    op.create_index(
        "ix_consultancy_requests_student_created",
        "consultancy_requests", ["student_id", "created_at"],
    )
    op.create_index(
        "ix_consultancy_requests_status_created",
        "consultancy_requests", ["status", "created_at"],
    )
    op.create_index(
        "ix_consultancy_requests_consultant",
        "consultancy_requests", ["assigned_consultant_profile_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_consultancy_requests_consultant", table_name="consultancy_requests")
    op.drop_index("ix_consultancy_requests_status_created", table_name="consultancy_requests")
    op.drop_index("ix_consultancy_requests_student_created", table_name="consultancy_requests")
    op.drop_table("consultancy_requests")
    op.drop_index("ix_consultancy_services_active_sort", table_name="consultancy_services")
    op.drop_table("consultancy_services")
