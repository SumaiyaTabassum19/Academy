from abc import ABC, abstractmethod
from datetime import datetime

from app.core.pagination import PaginationParams
from app.modules.notification.domain.entities import Notification


class INotificationRepository(ABC):
    @abstractmethod
    async def create(self, notification: Notification) -> Notification | None:
        """Persist a notification, or return None when its dedupe key exists.

        A None result is not an error — it means this exact message has already
        been queued, e.g. because an event was replayed.
        """

    @abstractmethod
    async def update(self, notification: Notification) -> Notification:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> Notification | None:
        pass

    @abstractmethod
    async def list_for_recipient(
        self, recipient_id: int, unread_only: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[Notification], int]:
        pass

    @abstractmethod
    async def unread_count(self, recipient_id: int) -> int:
        pass

    @abstractmethod
    async def mark_all_read(self, recipient_id: int) -> int:
        pass

    @abstractmethod
    async def list_pending(self, older_than: datetime, max_attempts: int, limit: int = 100) -> list[Notification]:
        """Notifications still awaiting delivery, for the dispatch sweep."""
