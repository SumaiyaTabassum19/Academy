from dataclasses import dataclass

from app.core.pagination import Page
from app.modules.course_enrollment.domain.entities import CourseEnrollment


@dataclass(frozen=True)
class EnrollStudentResult:
    enrollment: CourseEnrollment


@dataclass(frozen=True)
class UpdateEnrollmentResult:
    enrollment: CourseEnrollment


@dataclass(frozen=True)
class CancelEnrollmentResult:
    enrollment: CourseEnrollment


@dataclass(frozen=True)
class GetEnrollmentResult:
    enrollment: CourseEnrollment


@dataclass(frozen=True)
class ListEnrollmentsResult:
    page: Page[CourseEnrollment]
