"""The anonymous course surface.

Reachable with no credential, so the filtering cannot be optional: these
handlers read through `IPublicCourseRepository`, which cannot express "include
drafts", and serialise through `public_schemas`, which strips every lesson
`video_url`. A course page is trivially scrapable — a lesson URL served here is
served to everyone.
"""

from fastapi import APIRouter, Depends, Query, Response

from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.ratelimit import rate_limit
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.course.api.public_schemas import (
    PublicCategory,
    PublicCategoryListResponse,
    PublicCourseDetail,
    PublicCourseListResponse,
    PublicCourseSummary,
)
from app.modules.course.domain.exceptions import CourseNotFoundError
from app.modules.course.use_cases.public_catalog import GetPublicCourseUseCase, ListPublicCoursesUseCase
from app.modules.course_category.api.dependencies import get_list_categories_use_case
from app.modules.course_category.cqrs.query import ListCourseCategoriesQuery
from app.modules.course_category.domain.entities import CourseCategoryType
from app.modules.course_category.use_cases.list_categories import ListCourseCategoriesUseCase

from app.modules.course.api.dependencies import (  # isort: skip
    get_public_course_use_case,
    get_public_courses_use_case,
)

router = APIRouter(prefix="/public/courses", tags=["courses-public"], route_class=CleanRoute)
category_router = APIRouter(prefix="/public/course-categories", tags=["courses-public"], route_class=CleanRoute)

CATALOG_CACHE = "public, s-maxage=300, stale-while-revalidate=600"
DETAIL_CACHE = "public, s-maxage=600, stale-while-revalidate=1800"


@router.get(
    "",
    dependencies=[Depends(rate_limit(limit=120, window_seconds=60, scope="public:courses:list"))],
    response_model=SuccessEnvelope[PublicCourseListResponse],
    summary="Browse published courses",
)
async def list_courses(
    response: Response,
    category: str | None = Query(default=None, description="Category slug."),
    search: str | None = Query(default=None, max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListPublicCoursesUseCase = Depends(get_public_courses_use_case),
):
    page = await use_case.execute(
        category_slug=category, search=search, pagination=PaginationParams(offset=offset, limit=limit)
    )
    response.headers["Cache-Control"] = CATALOG_CACHE
    return SuccessEnvelope(
        statusCode=200,
        data=PublicCourseListResponse(
            items=[PublicCourseSummary.from_entity(i.course, i.price, i.enrolled_count, i.average_rating, i.review_count) for i in page.items],
            total=page.total,
            offset=page.offset,
            limit=page.limit,
        ),
    )


@category_router.get(
    "",
    dependencies=[Depends(rate_limit(limit=120, window_seconds=60, scope="public:categories:list"))],
    response_model=SuccessEnvelope[PublicCategoryListResponse],
    summary="Browse course categories",
)
async def list_categories(
    response: Response,
    type: CourseCategoryType | None = Query(default=None, description="Filter to one service line."),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListCourseCategoriesUseCase = Depends(get_list_categories_use_case),
):
    result = await use_case.execute(
        ListCourseCategoriesQuery(type=type, pagination=PaginationParams(offset=offset, limit=limit))
    )
    response.headers["Cache-Control"] = CATALOG_CACHE
    return SuccessEnvelope(
        statusCode=200,
        data=PublicCategoryListResponse(
            items=[
                PublicCategory(name=c.name, slug=c.slug, type=c.type.value, description=c.description)
                for c in result.page.items
            ],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.get(
    "/{slug}",
    dependencies=[Depends(rate_limit(limit=240, window_seconds=60, scope="public:courses:read"))],
    response_model=SuccessEnvelope[PublicCourseDetail],
    responses={404: {"model": ErrorEnvelope, "description": "No published course with that slug"}},
    summary="Read a published course",
)
async def get_course(
    slug: str, response: Response, use_case: GetPublicCourseUseCase = Depends(get_public_course_use_case)
):
    try:
        priced = await use_case.execute(slug)
    except CourseNotFoundError as e:
        raise AppException(code="COURSE_NOT_FOUND", status_code=404, detail=str(e)) from e
    response.headers["Cache-Control"] = DETAIL_CACHE
    return SuccessEnvelope(statusCode=200, data=PublicCourseDetail.from_entity(priced.course, priced.price, priced.enrolled_count, priced.average_rating, priced.review_count))
