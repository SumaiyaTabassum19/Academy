from dataclasses import dataclass, field

from app.core.pagination import PaginationParams


@dataclass(frozen=True)
class GetCourseByUuidQuery:
    uuid: str


@dataclass(frozen=True)
class ListCoursesQuery:
    category_id: int | None = None
    status: str | None = None
    pagination: PaginationParams = field(default_factory=PaginationParams)
    course_ids: list[int] | None = None