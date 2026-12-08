from dataclasses import dataclass, field

from app.core.pagination import PaginationParams


@dataclass(frozen=True)
class ListMySessionsQuery:
    user_id: int
    include_revoked: bool = False
    pagination: PaginationParams = field(default_factory=PaginationParams)


@dataclass(frozen=True)
class ListSessionsQuery:
    user_id: int | None = None
    include_revoked: bool = False
    pagination: PaginationParams = field(default_factory=PaginationParams)


@dataclass(frozen=True)
class GetSessionByUuidQuery:
    uuid: str
