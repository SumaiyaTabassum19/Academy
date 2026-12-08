"""Add course_lesson_progress

Revision ID: 0016
Revises: 0015
Create Date: 2026-08-26

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "course_lesson_progress",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("uuid", sa.UUID(), server_default=sa.text("uuid_generate_v7()"), nullable=False),
        sa.Column("enrollment_id", sa.Integer(), nullable=False),
        sa.Column("lesson_key", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="not_started", nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["enrollment_id"], ["course_enrollments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        # One row per lesson per enrolment, so completing a lesson twice cannot
        # inflate the progress percentage.
        sa.UniqueConstraint("enrollment_id", "lesson_key", name="uq_lesson_progress_enrollment_lesson"),
    )
    op.create_index("ix_lesson_progress_enrollment_id", "course_lesson_progress", ["enrollment_id"])


def downgrade() -> None:
    op.drop_index("ix_lesson_progress_enrollment_id", table_name="course_lesson_progress")
    op.drop_table("course_lesson_progress")
