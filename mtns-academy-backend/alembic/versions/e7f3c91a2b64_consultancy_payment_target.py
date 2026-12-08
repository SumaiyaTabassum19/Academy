"""Add consultancy request as a payment target."""

from alembic import op
import sqlalchemy as sa

revision = "e7f3c91a2b64"
down_revision = "d41e8c7b2a90"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "payments",
        sa.Column("consultancy_request_id", sa.Integer(), nullable=True),
    )

    op.add_column(
        "consultancy_requests",
        sa.Column("payment_type", sa.String(length=10), nullable=False, server_default="free"),
    )
    op.add_column(
        "consultancy_requests",
        sa.Column("approved_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
    )
    op.add_column(
        "consultancy_requests",
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="BDT"),
    )
    op.add_column(
        "consultancy_requests",
        sa.Column("payment_status", sa.String(length=20), nullable=False, server_default="not_required"),
    )
    op.drop_constraint(
        "ck_consultancy_requests_status",
        "consultancy_requests",
        type_="check",
    )
    op.create_check_constraint(
        "ck_consultancy_requests_status",
        "consultancy_requests",
        "status IN ('submitted','reviewing','assigned','awaiting_student','approved','awaiting_payment','in_progress','completed','rejected','cancelled')",
    )
    op.create_check_constraint(
        "ck_consultancy_requests_payment_type",
        "consultancy_requests",
        "payment_type IN ('free','paid')",
    )
    op.create_check_constraint(
        "ck_consultancy_requests_payment_status",
        "consultancy_requests",
        "payment_status IN ('not_required','unpaid','paid','failed','refund_pending','refunded')",
    )
    op.create_check_constraint(
        "ck_consultancy_requests_approved_amount",
        "consultancy_requests",
        "approved_amount >= 0",
    )

    op.create_foreign_key(
        "fk_payments_consultancy_request_id_consultancy_requests",
        "payments",
        "consultancy_requests",
        ["consultancy_request_id"],
        ["id"],
        ondelete="RESTRICT",
    )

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
            (enrollment_id IS NOT NULL
                AND counseling_booking_id IS NULL
                AND it_service_payment_id IS NULL
                AND rd_service_payment_id IS NULL
                AND consultancy_request_id IS NULL)
            OR
            (enrollment_id IS NULL
                AND counseling_booking_id IS NOT NULL
                AND it_service_payment_id IS NULL
                AND rd_service_payment_id IS NULL
                AND consultancy_request_id IS NULL)
            OR
            (enrollment_id IS NULL
                AND counseling_booking_id IS NULL
                AND it_service_payment_id IS NOT NULL
                AND rd_service_payment_id IS NULL
                AND consultancy_request_id IS NULL)
            OR
            (enrollment_id IS NULL
                AND counseling_booking_id IS NULL
                AND it_service_payment_id IS NULL
                AND rd_service_payment_id IS NOT NULL
                AND consultancy_request_id IS NULL)
            OR
            (enrollment_id IS NULL
                AND counseling_booking_id IS NULL
                AND it_service_payment_id IS NULL
                AND rd_service_payment_id IS NULL
                AND consultancy_request_id IS NOT NULL)
        )
        AND
        (
            it_service_payment_id IS NOT NULL
            OR rd_service_payment_id IS NOT NULL
            OR user_id IS NOT NULL
        )
        """,
    )

    op.create_index(
        "ix_payments_consultancy_request_id",
        "payments",
        ["consultancy_request_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_constraint("ck_consultancy_requests_approved_amount", "consultancy_requests", type_="check")
    op.drop_constraint("ck_consultancy_requests_payment_status", "consultancy_requests", type_="check")
    op.drop_constraint("ck_consultancy_requests_payment_type", "consultancy_requests", type_="check")
    op.drop_constraint("ck_consultancy_requests_status", "consultancy_requests", type_="check")
    op.create_check_constraint(
        "ck_consultancy_requests_status",
        "consultancy_requests",
        "status IN ('submitted','reviewing','assigned','awaiting_student','in_progress','completed','rejected','cancelled')",
    )
    op.drop_column("consultancy_requests", "payment_status")
    op.drop_column("consultancy_requests", "currency")
    op.drop_column("consultancy_requests", "approved_amount")
    op.drop_column("consultancy_requests", "payment_type")
    op.drop_index(
        "ix_payments_consultancy_request_id",
        table_name="payments",
    )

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
            (enrollment_id IS NOT NULL AND counseling_booking_id IS NULL
                AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL)
            OR
            (enrollment_id IS NULL AND counseling_booking_id IS NOT NULL
                AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL)
            OR
            (enrollment_id IS NULL AND counseling_booking_id IS NULL
                AND it_service_payment_id IS NOT NULL AND rd_service_payment_id IS NULL)
            OR
            (enrollment_id IS NULL AND counseling_booking_id IS NULL
                AND it_service_payment_id IS NULL AND rd_service_payment_id IS NOT NULL)
        )
        AND
        (it_service_payment_id IS NOT NULL OR rd_service_payment_id IS NOT NULL OR user_id IS NOT NULL)
        """,
    )

    op.drop_constraint(
        "fk_payments_consultancy_request_id_consultancy_requests",
        "payments",
        type_="foreignkey",
    )
    op.drop_column("payments", "consultancy_request_id")
