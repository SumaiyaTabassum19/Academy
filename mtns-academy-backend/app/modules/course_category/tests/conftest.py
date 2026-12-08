import pytest
import uuid_utils

from app.core.pagination import PaginationParams
from app.modules.course_category.domain.entities import CourseCategory, CourseCategoryType
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository


class InMemoryCourseCategoryRepository(ICourseCategoryRepository):
    def __init__(self) -> None:
        self._store: dict[int, CourseCategory] = {}
        self._next_id = 1

    def _find_by(self, predicate) -> CourseCategory | None:
        for cat in self._store.values():
            if predicate(cat):
                return cat
        return None

    async def get_by_id(self, category_id: int) -> CourseCategory | None:
        return self._store.get(category_id)

    async def get_by_uuid(self, uuid: str) -> CourseCategory | None:
        return self._find_by(lambda c: c.uuid == uuid)

    async def get_by_name(self, name: str) -> CourseCategory | None:
        return self._find_by(lambda c: c.name == name)

    async def create(self, category: CourseCategory) -> CourseCategory:
        category.id = self._next_id
        self._next_id += 1
        category.uuid = str(uuid_utils.uuid7())
        self._store[category.id] = category
        return category

    async def update(self, category: CourseCategory) -> CourseCategory:
        assert category.id is not None
        self._store[category.id] = category
        return category

    async def delete(self, uuid: str) -> None:
        cat = self._find_by(lambda c: c.uuid == uuid)
        if cat and cat.id:
            self._store.pop(cat.id, None)

    async def get_by_slug(self, slug: str) -> CourseCategory | None:
        return self._find_by(lambda c: c.slug == slug)

    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        return any(c.slug == slug and c.id != excluding_id for c in self._store.values())

    async def ancestor_ids(self, category_id: int) -> tuple[int, ...]:
        ancestors: list[int] = []
        seen = {category_id}
        current = self._store.get(category_id)
        while current is not None and current.parent_id is not None and current.parent_id not in seen:
            ancestors.append(current.parent_id)
            seen.add(current.parent_id)
            current = self._store.get(current.parent_id)
        return tuple(ancestors)

    async def child_count(self, category_id: int) -> int:
        return sum(1 for c in self._store.values() if c.parent_id == category_id)

    async def list_all(
        self,
        type: CourseCategoryType | None = None,
        parent_id: int | None = None,
        roots_only: bool = False,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CourseCategory], int]:
        items = sorted(self._store.values(), key=lambda c: c.name)
        if type is not None:
            items = [c for c in items if c.type is type]
        if roots_only:
            items = [c for c in items if c.parent_id is None]
        elif parent_id is not None:
            items = [c for c in items if c.parent_id == parent_id]
        total = len(items)
        return items[pagination.offset : pagination.offset + pagination.limit], total


@pytest.fixture
def category_repo() -> InMemoryCourseCategoryRepository:
    return InMemoryCourseCategoryRepository()
