import pytest
import uuid_utils

from app.core.pagination import PaginationParams
from app.modules.course.domain.entities import Course, CourseStatus
from app.modules.course.domain.interfaces import ICourseRepository
from app.modules.course_category.tests.conftest import InMemoryCourseCategoryRepository


class InMemoryCourseRepository(ICourseRepository):
    def __init__(self) -> None:
        self._store: dict[int, Course] = {}
        self._next_id = 1

    def _find_by(self, predicate) -> Course | None:
        for course in self._store.values():
            if predicate(course):
                return course
        return None

    async def get_by_id(self, course_id: int) -> Course | None:
        return self._store.get(course_id)

    async def get_by_uuid(self, uuid: str) -> Course | None:
        return self._find_by(lambda c: c.uuid == uuid)

    async def get_by_slug(self, slug: str) -> Course | None:
        return self._find_by(lambda c: c.slug == slug)

    async def create(self, course: Course) -> Course:
        course.id = self._next_id
        self._next_id += 1
        course.uuid = str(uuid_utils.uuid7())
        self._store[course.id] = course
        return course

    async def update(self, course: Course) -> Course:
        assert course.id is not None
        self._store[course.id] = course
        return course

    async def delete(self, uuid: str) -> None:
        c = self._find_by(lambda c: c.uuid == uuid)
        if c and c.id:
            self._store.pop(c.id, None)

    # async def list_all(
    #     self,
    #     category_id: int | None = None,
    #     status: CourseStatus | None = None,
    #     pagination: PaginationParams = PaginationParams(),
    # ) -> tuple[list[Course], int]:
    async def list_all(
        self,
        category_id: int | None = None,
        status: CourseStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
        course_ids: list[int] | None = None,
    ) -> tuple[list[Course], int]:
        items = list(self._store.values())

        if course_ids is not None:
            allowed_ids = set(course_ids)
            items = [c for c in items if c.id in allowed_ids]

        if category_id is not None:
            items = [c for c in items if category_id in c.category_ids]

        if status is not None:
            items = [c for c in items if c.status == status]

        total = len(items)

        return items[pagination.offset : pagination.offset + pagination.limit], total


@pytest.fixture
def course_repo() -> InMemoryCourseRepository:
    return InMemoryCourseRepository()


@pytest.fixture
def category_repo() -> InMemoryCourseCategoryRepository:
    return InMemoryCourseCategoryRepository()
