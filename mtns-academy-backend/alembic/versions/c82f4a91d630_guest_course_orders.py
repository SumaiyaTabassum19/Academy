"""Create guest course orders.

Revision ID: c82f4a91d630
Revises: d4e7b9c2a610
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "c82f4a91d630"
down_revision = "d4e7b9c2a610"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "guest_course_orders",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column(
            "uuid",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("uuid_generate_v7()"),
        ),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("course_uuid", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("course_slug", sa.String(255), nullable=False),
        sa.Column("course_name", sa.String(255), nullable=False),
        sa.Column("guest_name", sa.String(255), nullable=False),
        sa.Column("guest_email", sa.String(320), nullable=False),
        sa.Column("guest_phone", sa.String(32), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="BDT"),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("discount_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("vat_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("tax_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("service_charge_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("claim_token_hash", sa.String(128), nullable=True),
        sa.Column("claim_token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("claimed_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("uuid", name="uq_guest_course_orders_uuid"),
        sa.UniqueConstraint("idempotency_key", name="uq_guest_course_orders_idempotency"),
    )

    # Add guest course order as the sixth payment target.
    op.add_column(
        "payments",
        sa.Column(
            "guest_course_order_id",
            sa.Integer(),
            sa.ForeignKey("guest_course_orders.id", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    op.drop_constraint("ck_payments_exactly_one_target", "payments", type_="check")
    op.create_check_constraint(
        "ck_payments_exactly_one_target",
        "payments",
        "((enrollment_id IS NOT NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NOT NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NOT NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NOT NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NOT NULL AND guest_course_order_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NOT NULL)) AND "
        "(it_service_payment_id IS NOT NULL OR rd_service_payment_id IS NOT NULL OR guest_course_order_id IS NOT NULL OR user_id IS NOT NULL)",
    
    
    )
    op.create_index(
        "ix_payments_guest_course_order_id",
        "payments",
        ["guest_course_order_id"],
    )

    op.create_index("ix_guest_course_orders_course_id", "guest_course_orders", ["course_id"])
    op.create_index("ix_guest_course_orders_guest_email", "guest_course_orders", ["guest_email"])
    op.create_index("ix_guest_course_orders_status_expires_at", "guest_course_orders", ["status", "expires_at"])
    op.create_index("ix_guest_course_orders_claimed_user_id", "guest_course_orders", ["claimed_user_id"])


def downgrade():
    op.drop_index("ix_payments_guest_course_order_id", table_name="payments")
    op.drop_constraint("ck_payments_exactly_one_target", "payments", type_="check")
    op.create_check_constraint(
        "ck_payments_exactly_one_target",
        "payments",
        "((enrollment_id IS NOT NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NOT NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NOT NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NOT NULL AND consultancy_request_id IS NULL) OR "
        "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NOT NULL)) AND "
        "(it_service_payment_id IS NOT NULL OR rd_service_payment_id IS NOT NULL OR user_id IS NOT NULL)",
    )
    op.drop_column("payments", "guest_course_order_id")

    op.drop_index("ix_guest_course_orders_claimed_user_id", table_name="guest_course_orders")
    op.drop_index("ix_guest_course_orders_status_expires_at", table_name="guest_course_orders")
    op.drop_index("ix_guest_course_orders_guest_email", table_name="guest_course_orders")
    op.drop_index("ix_guest_course_orders_course_id", table_name="guest_course_orders")
    op.drop_table("guest_course_orders")

