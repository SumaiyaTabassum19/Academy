from dataclasses import dataclass

from app.core.pagination import Page
from app.modules.course_category.domain.entities import CourseCategory


@dataclass(frozen=True)
class CreateCourseCategoryResult:
    category: CourseCategory


@dataclass(frozen=True)
class UpdateCourseCategoryResult:
    category: CourseCategory


@dataclass(frozen=True)
class DeleteCourseCategoryResult:
    category: CourseCategory


@dataclass(frozen=True)
class GetCourseCategoryResult:
    category: CourseCategory


@dataclass(frozen=True)
class ListCourseCategoriesResult:
    page: Page[CourseCategory]
