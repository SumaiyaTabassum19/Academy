
"""add multiple course instructor and TA assignments

Revision ID: 7842edc16571
Revises: 0018
Create Date: 2026-11-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "7842edc16571"
down_revision: Union[str, Sequence[str], None] = "0018"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create multiple course instructor and TA assignment tables."""

    # Multiple instructors per course
    op.create_table(
        "course_instructors",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("instructor_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by", sa.Integer(), nullable=True),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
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
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name="fk_course_instructors_course_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["instructor_id"],
            ["users.id"],
            name="fk_course_instructors_instructor_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_by"],
            ["users.id"],
            name="fk_course_instructors_assigned_by",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint(
            "course_id",
            "instructor_id",
            name="uq_course_instructors_course_instructor",
        ),
    )

    op.create_index(
        "ix_course_instructors_instructor_id",
        "course_instructors",
        ["instructor_id"],
    )

    # Multiple teaching assistants per course
    op.create_table(
        "course_teaching_assistants",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("teaching_assistant_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by", sa.Integer(), nullable=True),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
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
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name="fk_course_tas_course_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["teaching_assistant_id"],
            ["users.id"],
            name="fk_course_tas_ta_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_by"],
            ["users.id"],
            name="fk_course_tas_assigned_by",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint(
            "course_id",
            "teaching_assistant_id",
            name="uq_course_tas_course_ta",
        ),
    )

    op.create_index(
        "ix_course_tas_teaching_assistant_id",
        "course_teaching_assistants",
        ["teaching_assistant_id"],
    )

    # Preserve existing single instructor assignments.
    # Historical assignment actor and timestamp are unavailable,
    # so assigned_by remains NULL and assigned_at uses migration time.
    op.execute(
        sa.text(
            """
            INSERT INTO course_instructors (
                course_id,
                instructor_id,
                assigned_by
            )
            SELECT
                id,
                instructor,
                NULL
            FROM courses
            WHERE instructor IS NOT NULL
            ON CONFLICT (course_id, instructor_id) DO NOTHING
            """
        )
    )

    # Preserve existing single teaching assistant assignments.
    op.execute(
        sa.text(
            """
            INSERT INTO course_teaching_assistants (
                course_id,
                teaching_assistant_id,
                assigned_by
            )
            SELECT
                id,
                teaching_assistant,
                NULL
            FROM courses
            WHERE teaching_assistant IS NOT NULL
            ON CONFLICT (course_id, teaching_assistant_id) DO NOTHING
            """
        )
    )


def downgrade() -> None:
    """Remove assignment tables without modifying legacy course columns."""

    op.drop_index(
        "ix_course_tas_teaching_assistant_id",
        table_name="course_teaching_assistants",
    )
    op.drop_table("course_teaching_assistants")

    op.drop_index(
        "ix_course_instructors_instructor_id",
        table_name="course_instructors",
    )
    op.drop_table("course_instructors")
