"""The anonymous course catalogue.

Prices are fetched alongside the courses rather than left to the serialiser, so
a page of twenty courses is two queries, not twenty-one.
"""

from dataclasses import dataclass

from app.core.pagination import PaginationParams
from app.modules.course.domain.entities import Course, CoursePrice
from app.modules.course.domain.exceptions import CourseNotFoundError
from app.modules.course.domain.interfaces import ICoursePriceRepository, IPublicCourseRepository


@dataclass(frozen=True)
class PricedCourse:
    course: Course
    price: CoursePrice | None
    enrolled_count: int = 0
    average_rating: float | None = None
    review_count: int = 0


@dataclass(frozen=True)
class PublicCatalogPage:
    items: list[PricedCourse]
    total: int
    offset: int
    limit: int


class ListPublicCoursesUseCase:
    def __init__(self, repo: IPublicCourseRepository, price_repo: ICoursePriceRepository) -> None:
        self.repo = repo
        self.price_repo = price_repo

    async def execute(
        self,
        category_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> PublicCatalogPage:
        courses, total = await self.repo.list_published(
            category_slug=category_slug, search=search, pagination=pagination
        )
        metrics_method = getattr(self.repo, "get_public_metrics", None)
        metrics = await metrics_method([c.id for c in courses if c.id]) if metrics_method else {}
        items = [
            PricedCourse(
                course=course,
                price=await self.price_repo.get_active_for_course(course.id) if course.id else None,
                **metrics.get(course.id, {}),
            )
            for course in courses
        ]
        return PublicCatalogPage(items=items, total=total, offset=pagination.offset, limit=pagination.limit)


class GetPublicCourseUseCase:
    def __init__(self, repo: IPublicCourseRepository, price_repo: ICoursePriceRepository) -> None:
        self.repo = repo
        self.price_repo = price_repo

    async def execute(self, slug: str) -> PricedCourse:
        course = await self.repo.get_published_by_slug(slug)
        if course is None:
            # Same message an unpublished course gives, so the response does not
            # reveal that the slug exists.
            raise CourseNotFoundError(f"Course '{slug}' not found.")
        price = await self.price_repo.get_active_for_course(course.id) if course.id else None
        metrics_method = getattr(self.repo, "get_public_metrics", None)
        metrics = await metrics_method([course.id]) if metrics_method and course.id else {}
        return PricedCourse(course=course, price=price, **metrics.get(course.id, {}))
