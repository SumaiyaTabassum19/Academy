from dataclasses import dataclass

from app.core.pagination import Page
from app.modules.course.domain.entities import Course


@dataclass(frozen=True)
class CreateCourseResult:
    course: Course


@dataclass(frozen=True)
class UpdateCourseResult:
    course: Course


@dataclass(frozen=True)
class DeleteCourseResult:
    course: Course


@dataclass(frozen=True)
class GetCourseResult:
    course: Course


@dataclass(frozen=True)
class ListCoursesResult:
    page: Page[Course]
