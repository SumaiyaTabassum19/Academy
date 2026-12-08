from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
import uuid_utils

from app.core.event_bus import InMemoryEventBus
from app.core.pagination import PaginationParams
from app.modules.session.domain.entities import RevocationReason, UserSession
from app.modules.session.domain.interfaces import ISessionRepository


class InMemorySessionRepository(ISessionRepository):
    def __init__(self) -> None:
        self.store: dict[str, UserSession] = {}
        self._next_id = 1

    def _find_by(self, predicate: Callable[[UserSession], bool]) -> UserSession | None:
        for item in self.store.values():
            if predicate(item):
                return item
        return None

    async def create(self, session: UserSession) -> UserSession:
        session.id = self._next_id
        self._next_id += 1
        if session.uuid is None:
            session.uuid = str(uuid_utils.uuid7())
        session.created_at = session.created_at or datetime.now(UTC)
        session.last_active_at = session.last_active_at or session.created_at
        self.store[session.uuid] = session
        return session

    async def get_by_uuid(self, uuid: str) -> UserSession | None:
        return self.store.get(uuid)

    async def get_by_refresh_jti(self, jti: str) -> UserSession | None:
        return self._find_by(lambda s: jti in (s.refresh_jti, s.previous_refresh_jti))

    async def update(self, session: UserSession) -> UserSession:
        assert session.uuid is not None
        self.store[session.uuid] = session
        return session

    def _for_user(self, user_id: int, include_revoked: bool) -> list[UserSession]:
        items = [s for s in self.store.values() if s.user_id == user_id]
        if not include_revoked:
            items = [s for s in items if s.is_active()]
        return sorted(items, key=lambda s: s.last_active_at or s.expires_at, reverse=True)

    async def list_for_user(
        self, user_id: int, include_revoked: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[UserSession], int]:
        items = self._for_user(user_id, include_revoked)
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)

    async def count_active_for_user(self, user_id: int) -> int:
        return len(self._for_user(user_id, include_revoked=False))

    async def revoke_all_for_user(
        self, user_id: int, reason: RevocationReason, except_uuid: str | None = None
    ) -> list[UserSession]:
        revoked = []
        for item in self._for_user(user_id, include_revoked=False):
            if except_uuid is not None and item.uuid == except_uuid:
                continue
            item.revoke(reason)
            revoked.append(item)
        return revoked

    async def revoke_immediately(self, session: UserSession, reason: RevocationReason) -> UserSession:
        session.revoke(reason)
        assert session.uuid is not None
        self.store[session.uuid] = session
        return session

    async def list_all(
        self,
        user_id: int | None = None,
        include_revoked: bool = False,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[UserSession], int]:
        items = list(self.store.values())
        if user_id is not None:
            items = [s for s in items if s.user_id == user_id]
        if not include_revoked:
            items = [s for s in items if s.is_active()]
        items = sorted(items, key=lambda s: s.last_active_at or s.expires_at, reverse=True)
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)


def make_session(
    user_id: int = 1, refresh_jti: str = "jti-1", device_label: str = "Chrome on macOS", expires_in_days: int = 7
) -> UserSession:
    return UserSession(
        user_id=user_id,
        refresh_jti=refresh_jti,
        expires_at=datetime.now(UTC) + timedelta(days=expires_in_days),
        device_label=device_label,
        ip_address="203.0.113.10",
        user_agent="Mozilla/5.0 (Macintosh) Chrome/120.0",
    )


@pytest.fixture
def session_repo() -> InMemorySessionRepository:
    return InMemorySessionRepository()


@pytest.fixture
def event_bus() -> InMemoryEventBus:
    return InMemoryEventBus()
