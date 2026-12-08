"""Create scholarship applications.

Revision ID: b6c4e8a21f30
Revises: 7d2e91a4bc60
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "b6c4e8a21f30"
down_revision = "7d2e91a4bc60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scholarship_applications",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column(
            "uuid", postgresql.UUID(as_uuid=True),
            server_default=sa.text("uuid_generate_v7()"), nullable=False,
        ),
        sa.Column("scholarship_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("phone_number", sa.String(40), nullable=False),
        sa.Column("education_level", sa.String(150), nullable=False),
        sa.Column("institution", sa.String(250), nullable=False),
        sa.Column("field_of_study", sa.String(200), nullable=False),
        sa.Column("graduation_year", sa.Integer(), nullable=False),
        sa.Column("motivation_statement", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), server_default="submitted", nullable=False),
        sa.Column("admin_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["scholarship_id"], ["scholarships.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint(
            "scholarship_id", "student_id",
            name="uq_scholarship_applications_scholarship_student",
        ),
        sa.CheckConstraint(
            "status IN ('submitted', 'under_review', 'shortlisted', 'accepted', 'rejected')",
            name="ck_scholarship_applications_status",
        ),
    )
    op.create_index(
        "ix_scholarship_applications_student",
        "scholarship_applications", ["student_id"],
    )
    op.create_index(
        "ix_scholarship_applications_scholarship",
        "scholarship_applications", ["scholarship_id"],
    )
    op.create_index(
        "ix_scholarship_applications_status",
        "scholarship_applications", ["status"],
    )


def downgrade() -> None:
    op.drop_index("ix_scholarship_applications_status", table_name="scholarship_applications")
    op.drop_index("ix_scholarship_applications_scholarship", table_name="scholarship_applications")
    op.drop_index("ix_scholarship_applications_student", table_name="scholarship_applications")
    op.drop_table("scholarship_applications")
