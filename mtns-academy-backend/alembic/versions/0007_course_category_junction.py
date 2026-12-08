"""replace course_category_id FK with course_category_map junction table

Revision ID: 0007
Revises: 0006
Create Date: 2026-06-08

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "course_category_map",
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["category_id"], ["course_categories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("course_id", "category_id"),
    )

    op.execute("""
        INSERT INTO course_category_map (course_id, category_id)
        SELECT id, course_category_id
        FROM courses
        WHERE course_category_id IS NOT NULL
    """)

    op.drop_constraint("courses_course_category_id_fkey", "courses", type_="foreignkey")
    op.drop_column("courses", "course_category_id")


def downgrade() -> None:
    op.add_column("courses", sa.Column("course_category_id", sa.Integer(), nullable=True))

    op.execute("""
        UPDATE courses c
        SET course_category_id = (
            SELECT category_id
            FROM course_category_map
            WHERE course_id = c.id
            LIMIT 1
        )
    """)

    op.create_foreign_key(
        "courses_course_category_id_fkey",
        "courses",
        "course_categories",
        ["course_category_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.drop_table("course_category_map")
