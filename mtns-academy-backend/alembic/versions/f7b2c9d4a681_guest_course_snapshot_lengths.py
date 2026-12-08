"""Expand guest course order course snapshot lengths."""

from alembic import op
import sqlalchemy as sa

revision = "f7b2c9d4a681"
down_revision = "c82f4a91d630"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "guest_course_orders",
        "course_name",
        existing_type=sa.String(length=255),
        type_=sa.String(length=300),
        existing_nullable=False,
    )
    op.alter_column(
        "guest_course_orders",
        "course_slug",
        existing_type=sa.String(length=255),
        type_=sa.String(length=300),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "guest_course_orders",
        "course_slug",
        existing_type=sa.String(length=300),
        type_=sa.String(length=255),
        existing_nullable=False,
    )
    op.alter_column(
        "guest_course_orders",
        "course_name",
        existing_type=sa.String(length=300),
        type_=sa.String(length=255),
        existing_nullable=False,
    )
