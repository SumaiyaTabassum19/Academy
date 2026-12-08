from abc import ABC, abstractmethod

from app.core.pagination import PaginationParams
from app.modules.announcement.domain.entities import Announcement, AnnouncementScope, AnnouncementStatus


class IAnnouncementRepository(ABC):
    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> Announcement | None:
        pass

    @abstractmethod
    async def create(self, announcement: Announcement) -> Announcement:
        pass

    @abstractmethod
    async def update(self, announcement: Announcement) -> Announcement:
        pass

    @abstractmethod
    async def delete(self, uuid: str) -> None:
        pass

    @abstractmethod
    async def list_all(
        self,
        scope: AnnouncementScope | None = None,
        status: AnnouncementStatus | None = None,
        course_id: int | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Announcement], int]:
        pass

    @abstractmethod
    async def list_visible_to(
        self,
        scopes: tuple[AnnouncementScope, ...],
        course_ids: tuple[int, ...],
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Announcement], int]:
        """Published announcements a single reader may see.

        Backs the in-app feed. A global announcement is one row read by every
        user, never one row written per user.
        """
