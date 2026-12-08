"""Create career jobs and applications."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c6e2a8f1d943"
down_revision = "a91c7e5d2b40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "career_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "uuid",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("uuid_generate_v7()"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(length=250), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("department", sa.String(length=200), nullable=False),
        sa.Column("employment_type", sa.String(length=80), nullable=False),
        sa.Column("location", sa.String(length=200), nullable=False),
        sa.Column(
            "workplace_type",
            sa.String(length=50),
            server_default="onsite",
            nullable=False,
        ),
        sa.Column("salary_range", sa.String(length=150), nullable=True),
        sa.Column("summary", sa.String(length=1000), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("responsibilities", sa.Text(), nullable=False),
        sa.Column("requirements", sa.Text(), nullable=False),
        sa.Column("benefits", sa.Text(), nullable=True),
        sa.Column("application_deadline", sa.Date(), nullable=True),
        sa.Column(
            "status", sa.String(length=20), server_default="draft", nullable=False
        ),
        sa.Column(
            "created_by_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("slug", name="uq_career_jobs_slug"),
    )
    op.create_index(
        "ix_career_jobs_public", "career_jobs", ["status", "deleted_at"]
    )
    op.create_index(
        "ix_career_jobs_department", "career_jobs", ["department"]
    )
    op.create_index(
        "ix_career_jobs_created", "career_jobs", ["created_at"]
    )

    op.create_table(
        "career_applications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "uuid",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("uuid_generate_v7()"),
            nullable=False,
        ),
        sa.Column(
            "job_id",
            sa.Integer(),
            sa.ForeignKey("career_jobs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("phone", sa.String(length=40), nullable=False),
        sa.Column("portfolio_url", sa.String(length=1000), nullable=True),
        sa.Column("cover_letter", sa.Text(), nullable=False),
        sa.Column("resume_storage_key", sa.String(length=1000), nullable=False),
        sa.Column("resume_filename", sa.String(length=255), nullable=False),
        sa.Column("resume_content_type", sa.String(length=150), nullable=False),
        sa.Column("resume_size_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default="received",
            nullable=False,
        ),
        sa.Column("admin_notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("uuid"),
    )
    op.create_index(
        "ix_career_applications_job", "career_applications", ["job_id"]
    )
    op.create_index(
        "ix_career_applications_status", "career_applications", ["status"]
    )
    op.create_index(
        "ix_career_applications_email", "career_applications", ["email"]
    )
    op.create_index(
        "ix_career_applications_created",
        "career_applications",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_career_applications_created", table_name="career_applications")
    op.drop_index("ix_career_applications_email", table_name="career_applications")
    op.drop_index("ix_career_applications_status", table_name="career_applications")
    op.drop_index("ix_career_applications_job", table_name="career_applications")
    op.drop_table("career_applications")

    op.drop_index("ix_career_jobs_created", table_name="career_jobs")
    op.drop_index("ix_career_jobs_department", table_name="career_jobs")
    op.drop_index("ix_career_jobs_public", table_name="career_jobs")
    op.drop_table("career_jobs")