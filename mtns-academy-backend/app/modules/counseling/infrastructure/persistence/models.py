from datetime import datetime
from decimal import Decimal

import uuid_utils
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin




class CounselingPackageModel(BaseModelMixin, Base):
    __tablename__ = "counseling_packages"
    __table_args__ = (
        CheckConstraint("duration_minutes > 0", name="ck_counseling_packages_duration_positive"),
        CheckConstraint("price >= 0", name="ck_counseling_packages_price_non_negative"),
        Index("ix_counseling_packages_active", "is_active"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=0, server_default=text("0")
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="BDT", server_default=text("'BDT'")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    created_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

class CounselingSlotModel(BaseModelMixin, Base):
    __tablename__ = "counseling_slots"
    __table_args__ = (
        Index("ix_counseling_slots_instructor_id", "instructor_id"),
        Index("ix_counseling_slots_status", "status"),
        CheckConstraint(
            "session_mode IN ('online', 'offline')",
            name="ck_counseling_slots_session_mode",
        ),
        CheckConstraint(
            "payment_flow IN ('approval_first', 'payment_first')",
            name="ck_counseling_slots_payment_flow",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    instructor_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    package_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("counseling_packages.id", ondelete="RESTRICT"),
        nullable=True,
    )
    package_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    session_mode: Mapped[str] = mapped_column(
        String(12), nullable=False, default="online", server_default=text("'online'")
    )
    meeting_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    venue_address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    payment_flow: Mapped[str] = mapped_column(
        String(20), nullable=False, default="approval_first",
        server_default=text("'approval_first'")
    )


class CounselingBookingModel(BaseModelMixin, Base):
    __tablename__ = "counseling_bookings"
    __table_args__ = (
        Index("ix_counseling_bookings_slot_id", "slot_id"),
        Index("ix_counseling_bookings_student_id", "student_id"),
        CheckConstraint(
            "payment_flow IN ('approval_first', 'payment_first')",
            name="ck_counseling_bookings_payment_flow",
        ),
        CheckConstraint(
            "payment_status IN ('unpaid', 'paid', 'not_required', 'refunded', 'refund_pending', 'refund_failed')",
            name="ck_counseling_bookings_payment_status",
        ),
        # Defence in depth for the guard in ApplyToSlotUseCase.
        Index(
            "uq_counseling_bookings_active_slot",
            "slot_id",
            unique=True,
            postgresql_where=text("status IN ('pending', 'approved')"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    slot_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("counseling_slots.id", ondelete="RESTRICT"), nullable=False
    )
    student_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    payment_flow: Mapped[str] = mapped_column(
        String(20), nullable=False, default="approval_first",
        server_default=text("'approval_first'")
    )
    payment_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="unpaid",
        server_default=text("'unpaid'")
    )


class CounselingBookingMessageModel(Base):
    """Messages exchanged by the student and staff for one counseling booking."""

    __tablename__ = "counseling_booking_messages"
    __table_args__ = (
        Index("ix_counseling_booking_messages_booking_created", "booking_id", "created_at"),
        Index("ix_counseling_booking_messages_sender", "sender_user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    booking_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("counseling_bookings.id", ondelete="CASCADE"),
        nullable=False,
    )
    sender_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    sender_role: Mapped[str] = mapped_column(String(20), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
