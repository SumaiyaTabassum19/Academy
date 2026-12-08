
from abc import ABC, abstractmethod

from app.core.pagination import PaginationParams
from app.modules.course.domain.entities import Course, CoursePrice, CourseStatus
from app.modules.user.domain.entities import User


class ICourseRepository(ABC):
    @abstractmethod
    async def get_by_id(self, course_id: int) -> Course | None:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> Course | None:
        pass

    @abstractmethod
    async def get_by_slug(self, slug: str) -> Course | None:
        pass

    @abstractmethod
    async def create(self, course: Course) -> Course:
        pass

    @abstractmethod
    async def update(self, course: Course) -> Course:
        pass

    @abstractmethod
    async def delete(self, uuid: str) -> None:
        pass

    @abstractmethod
    async def list_all(
        self,
        category_id: int | None = None,
        status: CourseStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
        course_ids: list[int] | None = None,
    ) -> tuple[list[Course], int]:
        pass


class ICoursePriceRepository(ABC):
    @abstractmethod
    async def get_active_for_course(self, course_id: int) -> CoursePrice | None:
        """The one active price for a course, or None when the course is free."""

    @abstractmethod
    async def get_by_id(self, price_id: int) -> CoursePrice | None:
        pass

    @abstractmethod
    async def list_for_course(self, course_id: int) -> list[CoursePrice]:
        """Full price history, newest first."""

    @abstractmethod
    async def supersede(self, course_id: int, price: CoursePrice) -> CoursePrice:
        """Deactivate the current active price and insert price in its place."""


class IPublicCourseRepository(ABC):
    """The read side for anonymous callers."""

    @abstractmethod
    async def get_published_by_slug(self, slug: str) -> Course | None:
        pass

    @abstractmethod
    async def list_published(
        self,
        category_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Course], int]:
        pass


class ICourseAssignmentRepository(ABC):
    """Persistence interface for multiple course instructor and TA assignments."""

    @abstractmethod
    async def list_candidates(self, role_name: str) -> list[User]:
        """Return active, non-deleted users having the requested role."""

    @abstractmethod
    async def resolve_candidate_ids(
        self,
        user_uuids: list[str],
        role_name: str,
    ) -> list[int]:
        """Resolve UUIDs to IDs only for active users with the requested role."""

    @abstractmethod
    async def get_assignments(self, course_id: int) -> tuple[list[User], list[User]]:
        """Return assigned instructors and teaching assistants."""

    @abstractmethod
    async def replace_assignments(
        self,
        course_id: int,
        instructor_ids: list[int],
        teaching_assistant_ids: list[int],
        assigned_by: int | None,
    ) -> None:
        """Replace both assignment sets within the current database transaction."""

    @abstractmethod
    async def list_course_ids_for_user(
        self,
        user_id: int,
        role_name: str,
    ) -> list[int]:
        """Return course IDs assigned to the user for the requested role."""
