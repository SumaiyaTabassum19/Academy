from abc import ABC, abstractmethod

from app.core.pagination import PaginationParams
from app.modules.course_category.domain.entities import CourseCategory, CourseCategoryType


class ICourseCategoryRepository(ABC):
    @abstractmethod
    async def get_by_id(self, category_id: int) -> CourseCategory | None:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> CourseCategory | None:
        pass

    @abstractmethod
    async def get_by_name(self, name: str) -> CourseCategory | None:
        pass

    @abstractmethod
    async def create(self, category: CourseCategory) -> CourseCategory:
        pass

    @abstractmethod
    async def update(self, category: CourseCategory) -> CourseCategory:
        pass

    @abstractmethod
    async def delete(self, uuid: str) -> None:
        pass

    @abstractmethod
    async def get_by_slug(self, slug: str) -> CourseCategory | None:
        pass

    @abstractmethod
    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        """Whether `slug` is in use. `excluding_id` lets a rename keep its own slug."""

    @abstractmethod
    async def ancestor_ids(self, category_id: int) -> tuple[int, ...]:
        """Every id on the path from `category_id` up to its root, nearest first."""

    @abstractmethod
    async def child_count(self, category_id: int) -> int:
        pass

    @abstractmethod
    async def list_all(
        self,
        type: CourseCategoryType | None = None,
        parent_id: int | None = None,
        roots_only: bool = False,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CourseCategory], int]:
        pass
