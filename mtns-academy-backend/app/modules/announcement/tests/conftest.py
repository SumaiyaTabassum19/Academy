import pytest
import uuid_utils

from app.core.event_bus import InMemoryEventBus
from app.core.pagination import PaginationParams
from app.modules.announcement.domain.entities import Announcement, AnnouncementScope, AnnouncementStatus
from app.modules.announcement.domain.interfaces import IAnnouncementRepository


class InMemoryAnnouncementRepository(IAnnouncementRepository):
    def __init__(self) -> None:
        self._store: dict[int, Announcement] = {}
        self._next_id = 1

    def _find_by_uuid(self, uuid: str) -> Announcement | None:
        for a in self._store.values():
            if a.uuid == uuid:
                return a
        return None

    async def get_by_uuid(self, uuid: str) -> Announcement | None:
        return self._find_by_uuid(uuid)

    async def create(self, announcement: Announcement) -> Announcement:
        announcement.id = self._next_id
        self._next_id += 1
        announcement.uuid = str(uuid_utils.uuid7())
        self._store[announcement.id] = announcement
        return announcement

    async def update(self, announcement: Announcement) -> Announcement:
        assert announcement.id is not None
        self._store[announcement.id] = announcement
        return announcement

    async def delete(self, uuid: str) -> None:
        a = self._find_by_uuid(uuid)
        if a and a.id:
            self._store.pop(a.id, None)

    async def list_all(
        self,
        scope: AnnouncementScope | None = None,
        status: AnnouncementStatus | None = None,
        course_id: int | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Announcement], int]:
        items = list(self._store.values())
        if scope is not None:
            items = [a for a in items if a.scope == scope]
        if status is not None:
            items = [a for a in items if a.status == status]
        if course_id is not None:
            items = [a for a in items if a.course_id == course_id]
        total = len(items)
        return items[pagination.offset : pagination.offset + pagination.limit], total

    async def list_visible_to(
        self,
        scopes: tuple[AnnouncementScope, ...],
        course_ids: tuple[int, ...],
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Announcement], int]:
        def visible(a: Announcement) -> bool:
            if a.status is not AnnouncementStatus.PUBLISHED or a.deleted_at is not None:
                return False
            if a.scope not in scopes:
                return False
            if a.scope is AnnouncementScope.COURSE_ONLY:
                return a.course_id in course_ids
            return True

        items = [a for a in self._store.values() if visible(a)]
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)


@pytest.fixture
def repo() -> InMemoryAnnouncementRepository:
    return InMemoryAnnouncementRepository()


@pytest.fixture
def event_bus() -> InMemoryEventBus:
    return InMemoryEventBus()


@pytest.fixture
def announcement_factory():
    def _factory(
        title: str = "Test Announcement",
        body: str = "Test body",
        scope: AnnouncementScope = AnnouncementScope.GLOBAL,
        course_id: int | None = None,
        announcer_id: int | None = None,
    ) -> Announcement:
        return Announcement(title=title, body=body, scope=scope, course_id=course_id, announcer_id=announcer_id)

    return _factory
