from fastapi import APIRouter, Depends, Query

from app.core.auth import require_permission
from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.course_category.api.dependencies import (
    get_category_query_use_case,
    get_create_category_use_case,
    get_delete_category_use_case,
    get_list_categories_use_case,
    get_update_category_use_case,
)
from app.modules.course_category.api.schemas import (
    CourseCategoryListResponse,
    CourseCategoryResponse,
    CreateCourseCategoryRequest,
    UpdateCourseCategoryRequest,
)
from app.modules.course_category.cqrs.command import (
    CreateCourseCategoryCommand,
    DeleteCourseCategoryCommand,
    UpdateCourseCategoryCommand,
)
from app.modules.course_category.cqrs.query import GetCourseCategoryByUuidQuery, ListCourseCategoriesQuery
from app.modules.course_category.domain.entities import CourseCategoryType
from app.modules.course_category.domain.exceptions import (
    CourseCategoryAlreadyExistsError,
    CourseCategoryCycleError,
    CourseCategoryHasChildrenError,
    CourseCategoryNotFoundError,
)
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase
from app.modules.course_category.use_cases.delete_category import DeleteCourseCategoryUseCase
from app.modules.course_category.use_cases.get_category import GetCourseCategoryUseCase
from app.modules.course_category.use_cases.list_categories import ListCourseCategoriesUseCase
from app.modules.course_category.use_cases.update_category import UpdateCourseCategoryUseCase

router = APIRouter(prefix="/course-categories", tags=["course-categories"], route_class=CleanRoute)

DOMAIN_TO_APP = {
    CourseCategoryAlreadyExistsError: ("COURSE_CATEGORY_ALREADY_EXISTS", 409),
    CourseCategoryNotFoundError: ("COURSE_CATEGORY_NOT_FOUND", 404),
    CourseCategoryCycleError: ("COURSE_CATEGORY_CYCLE", 422),
    CourseCategoryHasChildrenError: ("COURSE_CATEGORY_HAS_CHILDREN", 409),
}


def _map_error(exc: Exception) -> AppException:
    exc_class = type(exc)
    if exc_class in DOMAIN_TO_APP:
        code, status = DOMAIN_TO_APP[exc_class]
        return AppException(code=code, status_code=status, detail=str(exc))
    return AppException(code="UNKNOWN_ERROR", status_code=500, detail=str(exc))


@router.post(
    "",
    dependencies=[Depends(require_permission("course_category:create"))],
    response_model=SuccessEnvelope[CourseCategoryResponse],
    status_code=201,
    responses={409: {"model": ErrorEnvelope, "description": "Category already exists"}},
    summary="Create a course category",
)
async def create_category(
    request: CreateCourseCategoryRequest, use_case: CreateCourseCategoryUseCase = Depends(get_create_category_use_case)
):
    command = CreateCourseCategoryCommand(
        name=request.name, description=request.description, type=request.type, parent_uuid=request.parent_uuid
    )
    try:
        result = await use_case.execute(command)
    except (CourseCategoryAlreadyExistsError, CourseCategoryNotFoundError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=201, data=CourseCategoryResponse.from_entity(result.category))


@router.get(
    "",
    dependencies=[Depends(require_permission("course_category:list"))],
    response_model=SuccessEnvelope[CourseCategoryListResponse],
    summary="List course categories",
)
async def list_categories(
    type: CourseCategoryType | None = Query(default=None, description="Filter to one service line."),
    parent_uuid: str | None = Query(default=None, description="Only this category's direct children."),
    roots_only: bool = Query(default=False, description="Top-level categories only. Wins over parent_uuid."),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListCourseCategoriesUseCase = Depends(get_list_categories_use_case),
):
    query = ListCourseCategoriesQuery(
        type=type,
        parent_uuid=parent_uuid,
        roots_only=roots_only,
        pagination=PaginationParams(offset=offset, limit=limit),
    )
    try:
        result = await use_case.execute(query)
    except CourseCategoryNotFoundError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(
        statusCode=200,
        data=CourseCategoryListResponse(
            items=[CourseCategoryResponse.from_entity(c) for c in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.get(
    "/{uuid}",
    dependencies=[Depends(require_permission("course_category:read"))],
    response_model=SuccessEnvelope[CourseCategoryResponse],
    responses={404: {"model": ErrorEnvelope, "description": "Category not found"}},
    summary="Get a course category by UUID",
)
async def get_category(uuid: str, use_case: GetCourseCategoryUseCase = Depends(get_category_query_use_case)):
    query = GetCourseCategoryByUuidQuery(uuid=uuid)
    try:
        category = await use_case.by_uuid(query)
    except CourseCategoryNotFoundError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=CourseCategoryResponse.from_entity(category))


@router.patch(
    "/{uuid}",
    dependencies=[Depends(require_permission("course_category:update"))],
    response_model=SuccessEnvelope[CourseCategoryResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Category not found"},
        409: {"model": ErrorEnvelope, "description": "Name already taken"},
        422: {"model": ErrorEnvelope, "description": "That reparent would make a cycle"},
    },
    summary="Update a course category",
)
async def update_category(
    uuid: str,
    request: UpdateCourseCategoryRequest,
    use_case: UpdateCourseCategoryUseCase = Depends(get_update_category_use_case),
):
    command = UpdateCourseCategoryCommand(
        uuid=uuid,
        name=request.name,
        description=request.description,
        type=request.type,
        parent_uuid=request.parent_uuid,
    )
    try:
        result = await use_case.execute(command)
    except (CourseCategoryNotFoundError, CourseCategoryAlreadyExistsError, CourseCategoryCycleError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=CourseCategoryResponse.from_entity(result.category))


@router.delete(
    "/{uuid}",
    dependencies=[Depends(require_permission("course_category:delete"))],
    response_model=SuccessEnvelope[CourseCategoryResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Category not found"},
        409: {"model": ErrorEnvelope, "description": "Category still has subcategories"},
    },
    summary="Delete a course category",
)
async def delete_category(uuid: str, use_case: DeleteCourseCategoryUseCase = Depends(get_delete_category_use_case)):
    command = DeleteCourseCategoryCommand(uuid=uuid)
    try:
        result = await use_case.execute(command)
    except (CourseCategoryNotFoundError, CourseCategoryHasChildrenError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=CourseCategoryResponse.from_entity(result.category))
