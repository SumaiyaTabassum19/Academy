from abc import ABC, abstractmethod

from app.core.pagination import PaginationParams
from app.modules.course_enrollment.domain.entities import (
    CourseEnrollment,
    EnrollmentStatus,
    LessonProgress,
    PaymentStatus,
)


class ICourseEnrollmentRepository(ABC):
    @abstractmethod
    async def get_by_id(self, enrollment_id: int) -> CourseEnrollment | None:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> CourseEnrollment | None:
        pass

    @abstractmethod
    async def get_by_course_and_student(self, course_id: int, student_id: int) -> CourseEnrollment | None:
        pass

    @abstractmethod
    async def create(self, enrollment: CourseEnrollment) -> CourseEnrollment:
        pass

    @abstractmethod
    async def update(self, enrollment: CourseEnrollment) -> CourseEnrollment:
        pass

    @abstractmethod
    async def list_all(
        self,
        course_id: int | None = None,
        student_id: int | None = None,
        enrollment_status: EnrollmentStatus | None = None,
        payment_status: PaymentStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CourseEnrollment], int]:
        pass


class ILessonProgressRepository(ABC):
    @abstractmethod
    async def upsert(self, progress: LessonProgress) -> LessonProgress:
        """Record progress for one lesson, creating the row only once.

        Marking the same lesson complete twice must not create a second row —
        that would inflate the completion percentage.
        """

    @abstractmethod
    async def list_for_enrollment(self, enrollment_id: int) -> list[LessonProgress]:
        pass

    @abstractmethod
    async def completed_count(self, enrollment_id: int) -> int:
        pass
