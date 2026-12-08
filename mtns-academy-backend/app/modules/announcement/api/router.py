from fastapi import APIRouter, Depends, Query

from app.core.auth import require_permission
from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.announcement.api.dependencies import (
    get_create_announcement_use_case,
    get_delete_announcement_use_case,
    get_get_announcement_use_case,
    get_list_announcements_use_case,
    get_publish_announcement_use_case,
    get_update_announcement_use_case,
)
from app.modules.announcement.api.schemas import (
    AnnouncementListResponse,
    AnnouncementResponse,
    CreateAnnouncementRequest,
    UpdateAnnouncementRequest,
)
from app.modules.announcement.cqrs.command import (
    CreateAnnouncementCommand,
    DeleteAnnouncementCommand,
    PublishAnnouncementCommand,
    UpdateAnnouncementCommand,
)
from app.modules.announcement.cqrs.query import GetAnnouncementQuery, ListAnnouncementsQuery
from app.modules.announcement.domain.entities import AnnouncementScope, AnnouncementStatus
from app.modules.announcement.domain.exceptions import (
    AnnouncementAlreadyPublishedError,
    AnnouncementInvalidScopeError,
    AnnouncementNotFoundError,
)
from app.modules.announcement.use_cases.create_announcement import CreateAnnouncementUseCase
from app.modules.announcement.use_cases.delete_announcement import DeleteAnnouncementUseCase
from app.modules.announcement.use_cases.get_announcement import GetAnnouncementUseCase
from app.modules.announcement.use_cases.list_announcements import ListAnnouncementsUseCase
from app.modules.announcement.use_cases.publish_announcement import PublishAnnouncementUseCase
from app.modules.announcement.use_cases.update_announcement import UpdateAnnouncementUseCase

router = APIRouter(prefix="/announcements", tags=["announcements"], route_class=CleanRoute)

DOMAIN_TO_APP = {
    AnnouncementNotFoundError: ("ANNOUNCEMENT_NOT_FOUND", 404),
    AnnouncementInvalidScopeError: ("ANNOUNCEMENT_INVALID_SCOPE", 422),
    AnnouncementAlreadyPublishedError: ("ANNOUNCEMENT_ALREADY_PUBLISHED", 422),
}


def _map_error(exc: Exception) -> AppException:
    exc_class = type(exc)
    if exc_class in DOMAIN_TO_APP:
        code, status = DOMAIN_TO_APP[exc_class]
        return AppException(code=code, status_code=status, detail=str(exc))
    return AppException(code="UNKNOWN_ERROR", status_code=500, detail=str(exc))


@router.post(
    "",
    dependencies=[Depends(require_permission("announcement:create"))],
    response_model=SuccessEnvelope[AnnouncementResponse],
    status_code=201,
    responses={422: {"model": ErrorEnvelope, "description": "Invalid scope"}},
    summary="Create an announcement",
)
async def create_announcement(
    request: CreateAnnouncementRequest, use_case: CreateAnnouncementUseCase = Depends(get_create_announcement_use_case)
):
    command = CreateAnnouncementCommand(
        title=request.title,
        body=request.body,
        scope=request.scope.value,
        course_id=request.course_id,
        announcer_id=request.announcer_id,
        publish_at=request.publish_at,
    )
    try:
        result = await use_case.execute(command)
    except AnnouncementInvalidScopeError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=201, data=AnnouncementResponse.from_entity(result.announcement))


@router.get(
    "",
    dependencies=[Depends(require_permission("announcement:list"))],
    response_model=SuccessEnvelope[AnnouncementListResponse],
    summary="List announcements",
)
async def list_announcements(
    scope: AnnouncementScope | None = Query(default=None, description="Filter by scope."),
    status: AnnouncementStatus | None = Query(default=None, description="Filter by status."),
    course_id: int | None = Query(default=None, description="Filter by course ID."),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListAnnouncementsUseCase = Depends(get_list_announcements_use_case),
):
    query = ListAnnouncementsQuery(
        scope=scope.value if scope else None,
        status=status.value if status else None,
        course_id=course_id,
        pagination=PaginationParams(offset=offset, limit=limit),
    )
    result = await use_case.execute(query)
    return SuccessEnvelope(
        statusCode=200,
        data=AnnouncementListResponse(
            items=[AnnouncementResponse.from_entity(a) for a in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.get(
    "/{uuid}",
    dependencies=[Depends(require_permission("announcement:read"))],
    response_model=SuccessEnvelope[AnnouncementResponse],
    responses={404: {"model": ErrorEnvelope, "description": "Announcement not found"}},
    summary="Get an announcement by UUID",
)
async def get_announcement(uuid: str, use_case: GetAnnouncementUseCase = Depends(get_get_announcement_use_case)):
    query = GetAnnouncementQuery(uuid=uuid)
    try:
        announcement = await use_case.execute(query)
    except AnnouncementNotFoundError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=AnnouncementResponse.from_entity(announcement))


@router.patch(
    "/{uuid}",
    dependencies=[Depends(require_permission("announcement:update"))],
    response_model=SuccessEnvelope[AnnouncementResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Announcement not found"},
        422: {"model": ErrorEnvelope, "description": "Invalid scope or already published"},
    },
    summary="Update an announcement",
)
async def update_announcement(
    uuid: str,
    request: UpdateAnnouncementRequest,
    use_case: UpdateAnnouncementUseCase = Depends(get_update_announcement_use_case),
):
    command = UpdateAnnouncementCommand(
        uuid=uuid,
        title=request.title,
        body=request.body,
        scope=request.scope.value if request.scope else None,
        course_id=request.course_id,
        publish_at=request.publish_at,
    )
    try:
        result = await use_case.execute(command)
    except (AnnouncementNotFoundError, AnnouncementAlreadyPublishedError, AnnouncementInvalidScopeError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=AnnouncementResponse.from_entity(result.announcement))


@router.post(
    "/{uuid}/publish",
    dependencies=[Depends(require_permission("announcement:publish"))],
    response_model=SuccessEnvelope[AnnouncementResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Announcement not found"},
        422: {"model": ErrorEnvelope, "description": "Already published"},
    },
    summary="Publish an announcement",
)
async def publish_announcement(
    uuid: str, use_case: PublishAnnouncementUseCase = Depends(get_publish_announcement_use_case)
):
    command = PublishAnnouncementCommand(uuid=uuid)
    try:
        result = await use_case.execute(command)
    except (AnnouncementNotFoundError, AnnouncementAlreadyPublishedError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=AnnouncementResponse.from_entity(result.announcement))


@router.delete(
    "/{uuid}",
    dependencies=[Depends(require_permission("announcement:delete"))],
    response_model=SuccessEnvelope[dict],
    responses={404: {"model": ErrorEnvelope, "description": "Announcement not found"}},
    summary="Delete an announcement",
)
async def delete_announcement(
    uuid: str, use_case: DeleteAnnouncementUseCase = Depends(get_delete_announcement_use_case)
):
    command = DeleteAnnouncementCommand(uuid=uuid)
    try:
        await use_case.execute(command)
    except AnnouncementNotFoundError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data={})
