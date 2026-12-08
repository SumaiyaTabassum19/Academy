from dataclasses import dataclass

from app.modules.course_category.domain.entities import CourseCategoryType


@dataclass(frozen=True)
class CreateCourseCategoryCommand:
    name: str
    description: str | None = None
    type: CourseCategoryType = CourseCategoryType.ACADEMIC
    parent_uuid: str | None = None


@dataclass(frozen=True)
class UpdateCourseCategoryCommand:
    uuid: str
    name: str | None = None
    description: str | None = None
    type: CourseCategoryType | None = None
    # Sentinel, because None is a meaningful value here: it means "make this a
    # root". `UNSET` means "leave the parent alone".
    parent_uuid: str | None | object = "UNSET"


@dataclass(frozen=True)
class DeleteCourseCategoryCommand:
    uuid: str
