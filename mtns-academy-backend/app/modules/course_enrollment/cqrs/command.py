from dataclasses import dataclass


@dataclass(frozen=True)
class EnrollStudentCommand:
    course_id: int
    student_id: int
    payment_type: str = "paid"
    promo_used: str | None = None


@dataclass(frozen=True)
class UpdateEnrollmentCommand:
    uuid: str
    enrollment_status: str | None = None
    payment_status: str | None = None
    payment_type: str | None = None
    promo_used: str | None = None


@dataclass(frozen=True)
class CancelEnrollmentCommand:
    uuid: str
