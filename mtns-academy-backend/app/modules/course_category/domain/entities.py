from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from app.modules.course_category.domain.exceptions import CourseCategoryCycleError


class CourseCategoryType(StrEnum):
    """The PRD's two service lines. A category belongs to exactly one."""

    ACADEMIC = "academic"
    PROFESSIONAL = "professional"


@dataclass
class CourseCategory:
    name: str
    slug: str = ""
    type: CourseCategoryType = CourseCategoryType.ACADEMIC
    description: str | None = None
    parent_id: int | None = None
    id: int | None = None
    uuid: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def update_name(self, name: str) -> None:
        self.name = name

    def update_description(self, description: str | None) -> None:
        self.description = description

    def reparent(self, parent_id: int | None, ancestor_ids: tuple[int, ...] = ()) -> None:
        """Move under a new parent.

        `ancestor_ids` is the new parent's own ancestry, resolved by the caller.
        Both checks exist because a cycle is not recoverable through the API: a
        category inside its own subtree can never be listed, and therefore never
        edited back out.
        """
        if parent_id is not None and parent_id == self.id:
            raise CourseCategoryCycleError("A category cannot be its own parent.")
        if self.id is not None and self.id in ancestor_ids:
            raise CourseCategoryCycleError("That would put the category inside its own subtree.")
        self.parent_id = parent_id
