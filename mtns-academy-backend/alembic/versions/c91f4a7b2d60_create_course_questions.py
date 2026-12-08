"""Create centralized course questions inbox.

Revision ID: c91f4a7b2d60
Revises: b6c4e8a21f30
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c91f4a7b2d60"
down_revision = "b6c4e8a21f30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "course_questions",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column(
            "uuid", postgresql.UUID(as_uuid=True),
            server_default=sa.text("uuid_generate_v7()"), nullable=False,
        ),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), server_default="new", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("uuid"),
        sa.CheckConstraint(
            "status IN ('new', 'in_progress', 'answered')",
            name="ck_course_questions_status",
        ),
    )
    op.create_index(
        "ix_course_questions_course_created",
        "course_questions",
        ["course_id", "created_at"],
    )
    op.create_index(
        "ix_course_questions_status",
        "course_questions",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index("ix_course_questions_status", table_name="course_questions")
    op.drop_index("ix_course_questions_course_created", table_name="course_questions")
    op.drop_table("course_questions")
