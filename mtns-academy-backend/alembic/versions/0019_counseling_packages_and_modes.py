"""Add admin-managed counselling packages and session modes.

Revision ID: 0019_counseling_packages
Revises: 7842edc16571
"""
from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op

revision: str = "0019_counseling_packages"
down_revision: str | Sequence[str] | None = "7842edc16571"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

def upgrade() -> None:
    op.create_table(
        "counseling_packages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("uuid", sa.UUID(), server_default=sa.text("uuid_generate_v7()"), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(12, 2), server_default="0", nullable=False),
        sa.Column("currency", sa.String(3), server_default="BDT", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("duration_minutes > 0", name="ck_counseling_packages_duration_positive"),
        sa.CheckConstraint("price >= 0", name="ck_counseling_packages_price_non_negative"),
    )
    op.create_index("ix_counseling_packages_active", "counseling_packages", ["is_active"])
    op.add_column("counseling_slots", sa.Column("package_id", sa.Integer(), nullable=True))
    op.add_column("counseling_slots", sa.Column("package_name", sa.String(120), nullable=True))
    op.add_column("counseling_slots", sa.Column("duration_minutes", sa.Integer(), nullable=True))
    op.add_column("counseling_slots", sa.Column("price", sa.Numeric(12, 2), nullable=True))
    op.add_column("counseling_slots", sa.Column("currency", sa.String(3), nullable=True))
    op.add_column("counseling_slots", sa.Column("session_mode", sa.String(12), server_default="online", nullable=False))
    op.add_column("counseling_slots", sa.Column("meeting_url", sa.String(500), nullable=True))
    op.add_column("counseling_slots", sa.Column("venue_address", sa.String(500), nullable=True))
    op.create_foreign_key("fk_counseling_slots_package_id", "counseling_slots", "counseling_packages", ["package_id"], ["id"], ondelete="RESTRICT")
    op.create_check_constraint("ck_counseling_slots_session_mode", "counseling_slots", "session_mode IN ('online', 'offline')")

def downgrade() -> None:
    op.drop_constraint("ck_counseling_slots_session_mode", "counseling_slots", type_="check")
    op.drop_constraint("fk_counseling_slots_package_id", "counseling_slots", type_="foreignkey")
    op.drop_column("counseling_slots", "venue_address")
    op.drop_column("counseling_slots", "currency")
    op.drop_column("counseling_slots", "price")
    op.drop_column("counseling_slots", "duration_minutes")
    op.drop_column("counseling_slots", "package_name")
    op.drop_column("counseling_slots", "meeting_url")
    op.drop_column("counseling_slots", "session_mode")
    op.drop_column("counseling_slots", "package_id")
    op.drop_index("ix_counseling_packages_active", table_name="counseling_packages")
    op.drop_table("counseling_packages")
