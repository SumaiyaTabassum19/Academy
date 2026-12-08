from datetime import datetime
from decimal import Decimal

import uuid_utils
from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class GuestCourseOrderModel(Base):
    __tablename__ = "guest_course_orders"

    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_guest_course_orders_idempotency"),
        Index("ix_guest_course_orders_course_id", "course_id"),
        Index("ix_guest_course_orders_guest_email", "guest_email"),
        Index("ix_guest_course_orders_status_expires_at", "status", "expires_at"),
        Index("ix_guest_course_orders_claimed_user_id", "claimed_user_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )

    # Course identity and immutable checkout-time snapshots.
    course_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("courses.id", ondelete="RESTRICT"),
        nullable=False,
    )
    course_uuid: Mapped[UUID[str] | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    course_slug: Mapped[str] = mapped_column(String(300), nullable=False)
    course_name: Mapped[str] = mapped_column(String(300), nullable=False)

    # Guest-provided contact details; email ownership is not assumed.
    guest_name: Mapped[str] = mapped_column(String(255), nullable=False)
    guest_email: Mapped[str] = mapped_column(String(320), nullable=False)
    guest_phone: Mapped[str] = mapped_column(String(32), nullable=False)

    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="BDT")
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    vat_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    service_charge_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending", server_default="pending"
    )
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)

    # Only hashes of one-time claim tokens may be persisted.
    claim_token_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    claim_token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    claimed_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
