from uuid import UUID
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PaginatedResponse
from app.modules.course_enrollment.domain.entities import (
    CourseEnrollment,
    EnrollmentStatus,
    PaymentStatus,
    PaymentType,
)


class EnrollStudentRequest(BaseModel):
    course_id: int = Field(description="ID of the course to enroll in.")
    student_id: int = Field(description="ID of the student (user) to enroll.")
    payment_type: PaymentType = Field(
        default=PaymentType.PAID,
        description="Payment type.",
    )
    promo_used: str | None = Field(
        default=None,
        max_length=100,
        description="Promo code applied, if any.",
    )


class SelfEnrollRequest(BaseModel):
    course_uuid: UUID = Field(
        description="UUID of the published course to enroll the authenticated student in."
    )


class UpdateEnrollmentRequest(BaseModel):
    enrollment_status: EnrollmentStatus | None = Field(
        default=None,
        description="New enrollment status.",
    )
    payment_status: PaymentStatus | None = Field(
        default=None,
        description="New payment status.",
    )
    payment_type: PaymentType | None = Field(
        default=None,
        description="Updated payment type.",
    )
    promo_used: str | None = Field(
        default=None,
        max_length=100,
        description="Promo code applied.",
    )


class EnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    course_id: int
    course_name: str | None = None
    course_slug: str | None = None
    student_id: int
    enrollment_status: EnrollmentStatus
    payment_status: PaymentStatus
    payment_type: PaymentType
    promo_used: str | None
    currency: str | None = None
    total_amount: Decimal | None = None
    expires_at: datetime | None = None
    created_at: datetime | None
    updated_at: datetime | None

    @classmethod
    def from_entity(cls, enrollment: CourseEnrollment) -> "EnrollmentResponse":
        return cls(
            uuid=enrollment.uuid or "",
            course_id=enrollment.course_id,
            student_id=enrollment.student_id,
            enrollment_status=enrollment.enrollment_status,
            payment_status=enrollment.payment_status,
            payment_type=enrollment.payment_type,
            promo_used=enrollment.promo_used,
            currency=enrollment.currency,
            total_amount=enrollment.total_amount,
            expires_at=enrollment.expires_at,
            created_at=enrollment.created_at,
            updated_at=enrollment.updated_at,
        )


EnrollmentListResponse = PaginatedResponse[EnrollmentResponse]


class EnrollmentPickerCourseOption(BaseModel):
    id: int
    uuid: str
    name: str
    status: str


class EnrollmentPickerStudentOption(BaseModel):
    id: int
    uuid: str
    display_name: str
    email: str


class EnrollmentPickerOptionsResponse(BaseModel):
    courses: list[EnrollmentPickerCourseOption]
    students: list[EnrollmentPickerStudentOption]


class LessonPlaybackResponse(BaseModel):
    lesson_key: str
    playback_url: str = Field(
        description="Short-lived signed URL. Do not cache or share."
    )
    expires_at: int = Field(
        description="Unix seconds after which the URL stops working."
    )
    ttl_seconds: int


class LessonProgressResponse(BaseModel):
    lesson_key: str
    status: str
    completed_at: datetime | None


class CourseProgressResponse(BaseModel):
    enrollment_uuid: str
    total_lessons: int
    completed_lessons: int
    percent: int
    lessons: list[LessonProgressResponse]

