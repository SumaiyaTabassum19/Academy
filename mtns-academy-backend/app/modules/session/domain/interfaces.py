from abc import ABC, abstractmethod

from app.core.pagination import PaginationParams
from app.modules.session.domain.entities import RevocationReason, UserSession


class ISessionRepository(ABC):
    @abstractmethod
    async def create(self, session: UserSession) -> UserSession:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> UserSession | None:
        pass

    @abstractmethod
    async def get_by_refresh_jti(self, jti: str) -> UserSession | None:
        pass

    @abstractmethod
    async def update(self, session: UserSession) -> UserSession:
        pass

    @abstractmethod
    async def list_for_user(
        self, user_id: int, include_revoked: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[UserSession], int]:
        pass

    @abstractmethod
    async def count_active_for_user(self, user_id: int) -> int:
        pass

    @abstractmethod
    async def revoke_all_for_user(
        self, user_id: int, reason: RevocationReason, except_uuid: str | None = None
    ) -> list[UserSession]:
        """Revoke every active session for the user, returning the rows revoked.

        The caller needs those rows to write the matching cache markers.
        """

    @abstractmethod
    async def revoke_immediately(self, session: UserSession, reason: RevocationReason) -> UserSession:
        """Revoke and persist in a transaction of its own.

        Replay detection raises straight after revoking, which rolls the
        request's transaction back — an ordinary update would be silently
        undone and the compromised session would stay alive.
        """

    @abstractmethod
    async def list_all(
        self,
        user_id: int | None = None,
        include_revoked: bool = False,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[UserSession], int]:
        pass
