from dataclasses import dataclass, field

from app.core.pagination import PaginationParams


@dataclass(frozen=True)
class GetEnrollmentByUuidQuery:
    uuid: str


@dataclass(frozen=True)
class ListEnrollmentsQuery:
    course_id: int | None = None
    student_id: int | None = None
    enrollment_status: str | None = None
    payment_status: str | None = None
    pagination: PaginationParams = field(default_factory=PaginationParams)
