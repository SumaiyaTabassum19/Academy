"""Add shared IT/R&D service deliverables and immutable versions."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "f4a9c7d21e60"
down_revision = "dacd60e3153b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "service_deliverables",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("module", sa.String(10), nullable=False),
        sa.Column("request_uuid", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_uuid", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(250), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("service_slug", sa.String(150), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("ready_for_delivery", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("checklist", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("module IN ('it', 'rd')", name="ck_service_deliverable_module"),
        sa.CheckConstraint(
            "status IN ('draft', 'under_review', 'revision_required', 'approved', 'submitted')",
            name="ck_service_deliverable_status",
        ),
    )
    op.create_index(
        "ix_service_deliverables_project",
        "service_deliverables", ["module", "project_uuid"],
    )
    op.create_index(
        "ix_service_deliverables_request",
        "service_deliverables", ["module", "request_uuid"],
    )

    op.create_table(
        "service_deliverable_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("deliverable_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("service_deliverables.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(250), nullable=False),
        sa.Column("content_html", sa.Text(), nullable=True),
        sa.Column("content_markdown", sa.Text(), nullable=True),
        sa.Column("original_filename", sa.String(500), nullable=True),
        sa.Column("storage_key", sa.String(1000), nullable=True),
        sa.Column("mime_type", sa.String(200), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=True),
        sa.Column("sha256", sa.String(64), nullable=True),
        sa.Column("change_note", sa.Text(), nullable=True),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("created_by_user_id", sa.Integer(),
                  sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("deliverable_id", "version_number",
                            name="uq_service_deliverable_version_number"),
        sa.CheckConstraint("version_number > 0", name="ck_service_deliverable_version_positive"),
        sa.CheckConstraint(
            "status IN ('draft', 'under_review', 'revision_required', 'approved', 'submitted')",
            name="ck_service_deliverable_version_status",
        ),
        sa.CheckConstraint("file_size IS NULL OR file_size >= 0",
                           name="ck_service_deliverable_version_file_size"),
    )
    op.create_index(
        "ix_service_deliverable_versions_deliverable",
        "service_deliverable_versions", ["deliverable_id"],
    )

    op.create_table(
        "service_deliverable_reviews",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("deliverable_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("service_deliverables.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("version_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("service_deliverable_versions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("action", sa.String(30), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("actor_user_id", sa.Integer(),
                  sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "action IN ('submitted_for_review', 'revision_required', 'approved', 'submitted', 'ready_for_delivery')",
            name="ck_service_deliverable_review_action",
        ),
    )
    op.create_index(
        "ix_service_deliverable_reviews_deliverable",
        "service_deliverable_reviews", ["deliverable_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_service_deliverable_reviews_deliverable", table_name="service_deliverable_reviews")
    op.drop_table("service_deliverable_reviews")
    op.drop_index("ix_service_deliverable_versions_deliverable", table_name="service_deliverable_versions")
    op.drop_table("service_deliverable_versions")
    op.drop_index("ix_service_deliverables_request", table_name="service_deliverables")
    op.drop_index("ix_service_deliverables_project", table_name="service_deliverables")
    op.drop_table("service_deliverables")
