"""Add persistent course question replies and email delivery status.

Revision ID: d2e8a61c4f90
Revises: c91f4a7b2d60
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "d2e8a61c4f90"
down_revision = "c91f4a7b2d60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "course_question_replies",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column(
            "uuid",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("uuid_generate_v7()"),
            nullable=False,
        ),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("staff_user_id", sa.Integer(), nullable=True),
        sa.Column("staff_name", sa.String(201), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("email_status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("email_error", sa.Text(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["question_id"], ["course_questions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["staff_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("uuid"),
        sa.CheckConstraint(
            "email_status IN ('pending', 'sent', 'failed')",
            name="ck_course_question_replies_email_status",
        ),
    )
    op.create_index(
        "ix_course_question_replies_question_created",
        "course_question_replies",
        ["question_id", "created_at"],
    )
    op.create_index(
        "ix_course_question_replies_email_status",
        "course_question_replies",
        ["email_status"],
    )


def downgrade() -> None:
    op.drop_index("ix_course_question_replies_email_status", table_name="course_question_replies")
    op.drop_index("ix_course_question_replies_question_created", table_name="course_question_replies")
    op.drop_table("course_question_replies")
