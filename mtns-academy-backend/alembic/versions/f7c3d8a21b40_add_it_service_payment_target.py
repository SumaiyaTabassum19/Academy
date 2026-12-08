"""Add IT Service as a third generic payment target.

Revision ID: f7c3d8a21b40
Revises: e6b2a9c41d70
"""
from alembic import op
import sqlalchemy as sa

revision = "f7c3d8a21b40"
down_revision = "e6b2a9c41d70"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "payments",
        sa.Column("it_service_payment_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_payments_it_service_payment_id",
        "payments",
        "it_service_payments",
        ["it_service_payment_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    # Preserve existing course/counseling records while allowing guest IT payments.
    op.alter_column("payments", "user_id", existing_type=sa.Integer(), nullable=True)

    op.drop_constraint(
        "ck_payments_exactly_one_target",
        "payments",
        type_="check",
    )
    op.create_check_constraint(
        "ck_payments_exactly_one_target",
        "payments",
        """
        (
            (CASE WHEN enrollment_id IS NOT NULL THEN 1 ELSE 0 END) +
            (CASE WHEN counseling_booking_id IS NOT NULL THEN 1 ELSE 0 END) +
            (CASE WHEN it_service_payment_id IS NOT NULL THEN 1 ELSE 0 END)
        ) = 1
        AND (
            it_service_payment_id IS NOT NULL OR user_id IS NOT NULL
        )
        """,
    )
    op.create_index(
        "ix_payments_it_service_payment_id",
        "payments",
        ["it_service_payment_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_payments_it_service_payment_id", table_name="payments")
    op.drop_constraint("ck_payments_exactly_one_target", "payments", type_="check")
    op.create_check_constraint(
        "ck_payments_exactly_one_target",
        "payments",
        """
        (
            (enrollment_id IS NOT NULL AND counseling_booking_id IS NULL) OR
            (enrollment_id IS NULL AND counseling_booking_id IS NOT NULL)
        )
        """,
    )
    op.alter_column("payments", "user_id", existing_type=sa.Integer(), nullable=False)
    op.drop_constraint(
        "fk_payments_it_service_payment_id",
        "payments",
        type_="foreignkey",
    )
    op.drop_column("payments", "it_service_payment_id")