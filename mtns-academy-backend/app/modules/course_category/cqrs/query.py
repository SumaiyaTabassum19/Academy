from dataclasses import dataclass, field

from app.core.pagination import PaginationParams
from app.modules.course_category.domain.entities import CourseCategoryType


@dataclass(frozen=True)
class GetCourseCategoryByUuidQuery:
    uuid: str


@dataclass(frozen=True)
class ListCourseCategoriesQuery:
    type: CourseCategoryType | None = None
    parent_uuid: str | None = None
    roots_only: bool = False
    pagination: PaginationParams = field(default_factory=PaginationParams)
