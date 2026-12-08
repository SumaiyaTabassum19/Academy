"""Add assignment audit to rbac junctions

Revision ID: 0010
Revises: 0009
Create Date: 2026-07-10

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # role_permissions audit columns
    op.add_column(
        "role_permissions",
        sa.Column("assigned_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    op.add_column(
        "role_permissions",
        sa.Column("assigned_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # user_roles audit columns
    op.add_column(
        "user_roles",
        sa.Column("assigned_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    op.add_column(
        "user_roles",
        sa.Column("assigned_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("user_roles", "assigned_at")
    op.drop_column("user_roles", "assigned_by")
    op.drop_column("role_permissions", "assigned_at")
    op.drop_column("role_permissions", "assigned_by")
