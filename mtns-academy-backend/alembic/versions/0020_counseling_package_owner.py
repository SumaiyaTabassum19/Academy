"""Add ownership to counseling packages.

Revision ID: 0020_counseling_package_owner
Revises: 0019_counseling_packages
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020_counseling_package_owner"
down_revision: str | Sequence[str] | None = "0019_counseling_packages"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "counseling_packages",
        sa.Column("created_by", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_counseling_packages_created_by_users",
        "counseling_packages",
        "users",
        ["created_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_counseling_packages_created_by",
        "counseling_packages",
        ["created_by"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_counseling_packages_created_by",
        table_name="counseling_packages",
    )
    op.drop_constraint(
        "fk_counseling_packages_created_by_users",
        "counseling_packages",
        type_="foreignkey",
    )
    op.drop_column("counseling_packages", "created_by")
