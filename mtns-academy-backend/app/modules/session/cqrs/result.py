from dataclasses import dataclass

from app.core.pagination import Page
from app.modules.session.domain.entities import UserSession


@dataclass(frozen=True)
class ListSessionsResult:
    page: Page[UserSession]


@dataclass(frozen=True)
class GetSessionResult:
    session: UserSession


@dataclass(frozen=True)
class RevokeSessionResult:
    session: UserSession


@dataclass(frozen=True)
class RevokeOtherSessionsResult:
    revoked_count: int
