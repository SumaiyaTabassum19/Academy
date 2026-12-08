"""Add counseling_slots and counseling_bookings tables

Revision ID: 0011
Revises: 0010
Create Date: 2026-07-15

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "counseling_slots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("uuid", sa.UUID(), server_default=sa.text("uuid_generate_v7()"), nullable=False),
        sa.Column("instructor_id", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["instructor_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
    )
    op.create_index(op.f("ix_counseling_slots_instructor_id"), "counseling_slots", ["instructor_id"], unique=False)
    op.create_index(op.f("ix_counseling_slots_status"), "counseling_slots", ["status"], unique=False)

    op.create_table(
        "counseling_bookings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("uuid", sa.UUID(), server_default=sa.text("uuid_generate_v7()"), nullable=False),
        sa.Column("slot_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["slot_id"], ["counseling_slots.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
    )
    op.create_index(op.f("ix_counseling_bookings_slot_id"), "counseling_bookings", ["slot_id"], unique=False)
    op.create_index(op.f("ix_counseling_bookings_student_id"), "counseling_bookings", ["student_id"], unique=False)

    # Defense in depth: at most one active (pending/approved) booking per slot,
    # mirroring the guard already enforced in ApplyToSlotUseCase.
    op.create_index(
        "uq_counseling_bookings_active_slot",
        "counseling_bookings",
        ["slot_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending', 'approved')"),
    )


def downgrade() -> None:
    op.drop_index("uq_counseling_bookings_active_slot", table_name="counseling_bookings")
    op.drop_index(op.f("ix_counseling_bookings_student_id"), table_name="counseling_bookings")
    op.drop_index(op.f("ix_counseling_bookings_slot_id"), table_name="counseling_bookings")
    op.drop_table("counseling_bookings")
    op.drop_index(op.f("ix_counseling_slots_status"), table_name="counseling_slots")
    op.drop_index(op.f("ix_counseling_slots_instructor_id"), table_name="counseling_slots")
    op.drop_table("counseling_slots")
