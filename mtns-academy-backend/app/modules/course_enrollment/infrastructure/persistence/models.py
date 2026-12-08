from datetime import datetime
from decimal import Decimal

import uuid_utils
from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class CourseEnrollmentModel(BaseModelMixin, Base):
    __tablename__ = "course_enrollments"
    __table_args__ = (
        UniqueConstraint("course_id", "student_id", name="uq_course_enrollment_course_student"),
        Index("ix_course_enrollments_course_id", "course_id"),
        Index("ix_course_enrollments_student_id", "student_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False)
    student_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    enrollment_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    payment_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    payment_type: Mapped[str] = mapped_column(String(20), nullable=False, default="paid")
    promo_used: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Frozen at enrolment. A later price change must never rewrite what someone
    # was actually charged, so these are copies rather than a join.
    price_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("course_prices.id", ondelete="RESTRICT"), nullable=True
    )
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    vat_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    tax_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    service_charge_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    total_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LessonProgressModel(BaseModelMixin, Base):
    __tablename__ = "course_lesson_progress"
    __table_args__ = (
        # One row per lesson per enrolment; marking the same lesson complete
        # twice must not create a second row and inflate the percentage.
        UniqueConstraint("enrollment_id", "lesson_key", name="uq_lesson_progress_enrollment_lesson"),
        Index("ix_lesson_progress_enrollment_id", "enrollment_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    enrollment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("course_enrollments.id", ondelete="CASCADE"), nullable=False
    )
    # Opaque address into the course's content JSON; courses have no lesson table.
    lesson_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="not_started", default="not_started")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
