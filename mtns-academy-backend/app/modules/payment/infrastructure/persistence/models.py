from datetime import datetime
from decimal import Decimal

import uuid_utils
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin

JsonDict = dict[str, object]


class PaymentModel(BaseModelMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        # Layer one of idempotency: the same intent submitted twice returns the
        # existing payment instead of charging again.
        UniqueConstraint("idempotency_key", name="uq_payments_idempotency_key"),
        UniqueConstraint("merchant_ref", name="uq_payments_merchant_ref"),
        UniqueConstraint("provider", "gateway_transaction_id", name="uq_payments_provider_txn"),
        CheckConstraint(
            "((enrollment_id IS NOT NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NULL) OR "
            "(enrollment_id IS NULL AND counseling_booking_id IS NOT NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NULL) OR "
            "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NOT NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NULL) OR "
            "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NOT NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NULL) OR "
            "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NOT NULL AND guest_course_order_id IS NULL) OR "
            "(enrollment_id IS NULL AND counseling_booking_id IS NULL AND it_service_payment_id IS NULL AND rd_service_payment_id IS NULL AND consultancy_request_id IS NULL AND guest_course_order_id IS NOT NULL)) AND "
            "(it_service_payment_id IS NOT NULL OR rd_service_payment_id IS NOT NULL OR guest_course_order_id IS NOT NULL OR user_id IS NOT NULL)",
            name="ck_payments_exactly_one_target",
        ),
        Index("ix_payments_enrollment_id", "enrollment_id"),
        Index("ix_payments_counseling_booking_id", "counseling_booking_id"),
        Index("ix_payments_it_service_payment_id", "it_service_payment_id"),
        Index("ix_payments_rd_service_payment_id", "rd_service_payment_id"),
        Index("ix_payments_consultancy_request_id", "consultancy_request_id"),
        Index("ix_payments_guest_course_order_id", "guest_course_order_id"),
        Index("ix_payments_user_id", "user_id"),
        Index("ix_payments_status", "status"),
        # Serves the reconciliation sweep over payments stuck in a live state.
        Index("ix_payments_status_created_at", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    # RESTRICT on both: a row backing money must never disappear underneath it.
    enrollment_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("course_enrollments.id", ondelete="RESTRICT"), nullable=True
    )
    counseling_booking_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("counseling_bookings.id", ondelete="RESTRICT"), nullable=True
    )
    it_service_payment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("it_service_payments.id", ondelete="RESTRICT"),
        nullable=True,
    )
    rd_service_payment_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rd_service_payments.id", ondelete="RESTRICT"), nullable=True
    )
    consultancy_request_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("consultancy_requests.id", ondelete="RESTRICT"),
        nullable=True,
    )
    guest_course_order_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("guest_course_orders.id", ondelete="RESTRICT"), nullable=True
    )
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="BDT", default="BDT")
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="initiated", default="initiated")
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False)
    merchant_ref: Mapped[str] = mapped_column(String(64), nullable=False)
    gateway_transaction_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    gateway_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    redirect_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_response: Mapped[JsonDict | None] = mapped_column(JSONB, nullable=True)


class PaymentEventModel(BaseModelMixin, Base):
    __tablename__ = "payment_events"
    __table_args__ = (
        # Layer two of idempotency: a retried webhook fails to insert here, and
        # that IntegrityError is how a repeat delivery is recognised.
        UniqueConstraint("provider", "provider_event_id", name="uq_payment_events_provider_event"),
        Index("ix_payment_events_payment_id", "payment_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    payment_id: Mapped[int] = mapped_column(Integer, ForeignKey("payments.id", ondelete="CASCADE"), nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    signature_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false", default=False)
    provider_event_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload: Mapped[JsonDict | None] = mapped_column(JSONB, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class RefundModel(BaseModelMixin, Base):
    __tablename__ = "refunds"
    __table_args__ = (Index("ix_refunds_payment_id", "payment_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    payment_id: Mapped[int] = mapped_column(Integer, ForeignKey("payments.id", ondelete="RESTRICT"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="requested", default="requested")
    gateway_refund_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    requested_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    approved_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    raw_response: Mapped[JsonDict | None] = mapped_column(JSONB, nullable=True)
