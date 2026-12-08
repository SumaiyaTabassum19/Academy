from dataclasses import dataclass, field

from app.core.pagination import PaginationParams


@dataclass(frozen=True)
class GetAnnouncementQuery:
    uuid: str


@dataclass(frozen=True)
class ListAnnouncementsQuery:
    scope: str | None = None
    status: str | None = None
    course_id: int | None = None
    pagination: PaginationParams = field(default_factory=PaginationParams)
