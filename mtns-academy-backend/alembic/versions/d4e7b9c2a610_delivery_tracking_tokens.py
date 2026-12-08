"""Separate IT/RD delivery tracking tokens

Revision ID: d4e7b9c2a610
Revises: b91398430e67
"""
from alembic import op
import sqlalchemy as sa

revision = "d4e7b9c2a610"
down_revision = "b91398430e67"
branch_labels = None
depends_on = None


def upgrade():
    for table, request_table in (
        ("it_service_delivery_tracking_tokens", "it_service_requests"),
        ("rd_service_delivery_tracking_tokens", "rd_service_requests"),
    ):
        op.create_table(
            table,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("request_id", sa.Integer(), sa.ForeignKey(f"{request_table}.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint("request_id", name=f"uq_{table}_request_id"),
            sa.UniqueConstraint("token_hash", name=f"uq_{table}_token_hash"),
        )


def downgrade():
    op.drop_table("rd_service_delivery_tracking_tokens")
    op.drop_table("it_service_delivery_tracking_tokens")
