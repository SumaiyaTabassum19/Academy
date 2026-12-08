from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from app.modules.course_enrollment.domain.exceptions import InvalidEnrollmentStatusTransitionError


class EnrollmentStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentType(StrEnum):
    FREE = "free"
    PAID = "paid"
    PARTIAL = "partial"


@dataclass
class CourseEnrollment:
    course_id: int
    student_id: int
    id: int | None = None
    uuid: str | None = None
    enrollment_status: EnrollmentStatus = EnrollmentStatus.PENDING
    payment_status: PaymentStatus = PaymentStatus.PENDING
    payment_type: PaymentType = PaymentType.PAID
    promo_used: str | None = None
    price_id: int | None = None
    currency: str | None = None
    unit_price: Decimal | None = None
    discount_amount: Decimal | None = None
    vat_amount: Decimal | None = None
    tax_amount: Decimal | None = None
    service_charge_amount: Decimal | None = None
    total_amount: Decimal | None = None
    expires_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    def activate(self) -> None:
        self.enrollment_status = EnrollmentStatus.ACTIVE

    def complete(self) -> None:
        self.enrollment_status = EnrollmentStatus.COMPLETED

    def cancel(self) -> None:
        if self.enrollment_status == EnrollmentStatus.CANCELLED:
            raise InvalidEnrollmentStatusTransitionError("Enrollment is already cancelled.")
        self.enrollment_status = EnrollmentStatus.CANCELLED

    def mark_paid(self) -> None:
        self.payment_status = PaymentStatus.PAID

    def mark_refunded(self) -> None:
        self.payment_status = PaymentStatus.REFUNDED


class LessonProgressStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


@dataclass
class LessonProgress:
    """One learner's progress through one lesson.

    ``lesson_key`` is an opaque string addressing a lesson inside the course's
    ``content`` JSON. Courses have no lesson table, so a foreign key is not
    available; uniqueness is per (enrollment, lesson_key).
    """

    enrollment_id: int
    lesson_key: str
    id: int | None = None
    uuid: str | None = None
    status: LessonProgressStatus = LessonProgressStatus.NOT_STARTED
    completed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    def complete(self) -> None:
        self.status = LessonProgressStatus.COMPLETED
        self.completed_at = datetime.now(UTC)

    def start(self) -> None:
        if self.status is LessonProgressStatus.NOT_STARTED:
            self.status = LessonProgressStatus.IN_PROGRESS
