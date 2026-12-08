from fastapi import APIRouter, Depends, Query

from app.core.auth import require_authenticated_user, require_permission
from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.notification.api.dependencies import get_dispatcher, get_feed_use_case, get_notification_repo
from app.modules.notification.api.schemas import (
    DispatchSweepResponse,
    FeedItemResponse,
    FeedListResponse,
    MarkReadResponse,
    NotificationListResponse,
    NotificationResponse,
    UnreadCountResponse,
)
from app.modules.notification.domain.interfaces import INotificationRepository
from app.modules.notification.use_cases.dispatch import NotificationDispatcher
from app.modules.notification.use_cases.feed import GetFeedUseCase
from app.modules.user.domain.entities import User

router = APIRouter(prefix="/notifications", tags=["notifications"], route_class=CleanRoute)


# Self-service routes carry no RBAC permission, for the same reason /sessions/me
# does not: roles are assigned by hand, and gating a user's own inbox would lock
# most accounts out of it.


@router.get("/unread-count", response_model=SuccessEnvelope[UnreadCountResponse], summary="My unread count")
async def unread_count(
    current_user: User = Depends(require_authenticated_user),
    repo: INotificationRepository = Depends(get_notification_repo),
):
    assert current_user.id is not None
    return SuccessEnvelope(statusCode=200, data=UnreadCountResponse(unread=await repo.unread_count(current_user.id)))


@router.post("/read-all", response_model=SuccessEnvelope[MarkReadResponse], summary="Mark everything read")
async def mark_all_read(
    current_user: User = Depends(require_authenticated_user),
    repo: INotificationRepository = Depends(get_notification_repo),
):
    assert current_user.id is not None
    return SuccessEnvelope(statusCode=200, data=MarkReadResponse(updated=await repo.mark_all_read(current_user.id)))


@router.post(
    "/dispatch",
    dependencies=[Depends(require_permission("notification:send"))],
    response_model=SuccessEnvelope[DispatchSweepResponse],
    summary="Retry undelivered notifications",
)
async def dispatch_sweep(dispatcher: NotificationDispatcher = Depends(get_dispatcher)):
    """Deliver anything still pending. Also runs as a job."""
    result = await dispatcher.sweep()
    return SuccessEnvelope(
        statusCode=200,
        data=DispatchSweepResponse(examined=result.examined, delivered=result.delivered, failed=result.failed),
    )


@router.get("/feed", response_model=SuccessEnvelope[FeedListResponse], summary="My feed")
async def feed(
    unread_only: bool = Query(
        default=False, description="Personal notifications only — broadcasts have no read state."
    ),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    current_user: User = Depends(require_authenticated_user),
    use_case: GetFeedUseCase = Depends(get_feed_use_case),
):
    """Personal notifications unioned with the announcements this reader may see.

    A broadcast is read from its single announcement row, not copied per user.
    """
    assert current_user.id is not None
    page = await use_case.execute(
        user_id=current_user.id,
        unread_only=unread_only,
        include_admin_scope=current_user.is_superuser,
        pagination=PaginationParams(offset=offset, limit=limit),
    )
    return SuccessEnvelope(
        statusCode=200,
        data=FeedListResponse(
            items=[FeedItemResponse.from_item(i) for i in page.items],
            total=page.total,
            offset=page.offset,
            limit=page.limit,
        ),
    )


@router.get("", response_model=SuccessEnvelope[NotificationListResponse], summary="My notifications")
async def list_notifications(
    unread_only: bool = Query(default=False),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    current_user: User = Depends(require_authenticated_user),
    repo: INotificationRepository = Depends(get_notification_repo),
):
    assert current_user.id is not None
    items, total = await repo.list_for_recipient(
        current_user.id, unread_only=unread_only, pagination=PaginationParams(offset=offset, limit=limit)
    )
    return SuccessEnvelope(
        statusCode=200,
        data=NotificationListResponse(
            items=[NotificationResponse.from_entity(n) for n in items], total=total, offset=offset, limit=limit
        ),
    )


@router.post(
    "/{uuid}/read",
    response_model=SuccessEnvelope[NotificationResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Not your notification"},
        404: {"model": ErrorEnvelope, "description": "Not found"},
    },
    summary="Mark one notification read",
)
async def mark_read(
    uuid: str,
    current_user: User = Depends(require_authenticated_user),
    repo: INotificationRepository = Depends(get_notification_repo),
):
    notification = await repo.get_by_uuid(uuid)
    if notification is None:
        raise AppException(code="NOTIFICATION_NOT_FOUND", status_code=404, detail="Notification not found.")
    if notification.recipient_id != current_user.id:
        # Same message a missing uuid would give, so this cannot be used to
        # discover which notification uuids exist.
        raise AppException(code="NOTIFICATION_NOT_FOUND", status_code=404, detail="Notification not found.")

    notification.mark_read()
    saved = await repo.update(notification)
    return SuccessEnvelope(statusCode=200, data=NotificationResponse.from_entity(saved))
