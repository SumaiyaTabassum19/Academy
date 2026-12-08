from fastapi import APIRouter, Depends, Query

from app.core.auth import require_authenticated_user, require_permission
from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.auth.api.dependencies import get_current_session_uuid
from app.modules.session.api.dependencies import (
    get_get_session_use_case,
    get_list_my_sessions_use_case,
    get_list_sessions_use_case,
    get_revoke_other_sessions_use_case,
    get_revoke_session_use_case,
)
from app.modules.session.api.schemas import (
    RevokeOtherSessionsResponse,
    RevokeSessionResponse,
    SessionListResponse,
    SessionResponse,
)
from app.modules.session.cqrs.command import RevokeOtherSessionsCommand, RevokeSessionCommand
from app.modules.session.cqrs.query import GetSessionByUuidQuery, ListMySessionsQuery, ListSessionsQuery
from app.modules.session.domain.exceptions import NotSessionOwnerError, SessionAlreadyRevokedError, SessionNotFoundError
from app.modules.session.use_cases.get_session import GetSessionUseCase
from app.modules.session.use_cases.list_my_sessions import ListMySessionsUseCase
from app.modules.session.use_cases.list_sessions import ListSessionsUseCase
from app.modules.session.use_cases.revoke_other_sessions import RevokeOtherSessionsUseCase
from app.modules.session.use_cases.revoke_session import RevokeSessionUseCase
from app.modules.user.domain.entities import User

router = APIRouter(prefix="/sessions", tags=["sessions"], route_class=CleanRoute)

DOMAIN_TO_APP = {
    SessionNotFoundError: ("SESSION_NOT_FOUND", 404),
    NotSessionOwnerError: ("NOT_SESSION_OWNER", 403),
    SessionAlreadyRevokedError: ("SESSION_ALREADY_REVOKED", 409),
}


def _map_error(exc: Exception) -> AppException:
    exc_class = type(exc)
    if exc_class in DOMAIN_TO_APP:
        code, status = DOMAIN_TO_APP[exc_class]
        return AppException(code=code, status_code=status, detail=str(exc))
    return AppException(code="UNKNOWN_ERROR", status_code=500, detail=str(exc))


# NOTE: /me routes are declared before /{uuid} so "me" is not read as a uuid.
#
# The self-service routes below deliberately carry no RBAC permission. Roles are
# assigned by hand and most accounts have none, so gating a user's own device
# list would lock the entire user base out of their own security settings.
# /auth/profile sets the same precedent.


@router.get("/me", response_model=SuccessEnvelope[SessionListResponse], summary="List my active devices")
async def list_my_sessions(
    include_revoked: bool = Query(default=False, description="Include revoked sessions."),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    current_user: User = Depends(require_authenticated_user),
    current_session_uuid: str | None = Depends(get_current_session_uuid),
    use_case: ListMySessionsUseCase = Depends(get_list_my_sessions_use_case),
):
    assert current_user.id is not None
    result = await use_case.execute(
        ListMySessionsQuery(
            user_id=current_user.id,
            include_revoked=include_revoked,
            pagination=PaginationParams(offset=offset, limit=limit),
        )
    )
    return SuccessEnvelope(
        statusCode=200,
        data=SessionListResponse(
            items=[SessionResponse.from_entity(s, current_session_uuid) for s in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.post(
    "/me/revoke-others",
    response_model=SuccessEnvelope[RevokeOtherSessionsResponse],
    summary="Sign out of every other device",
)
async def revoke_other_sessions(
    current_user: User = Depends(require_authenticated_user),
    current_session_uuid: str | None = Depends(get_current_session_uuid),
    use_case: RevokeOtherSessionsUseCase = Depends(get_revoke_other_sessions_use_case),
):
    assert current_user.id is not None
    result = await use_case.execute(
        RevokeOtherSessionsCommand(user_id=current_user.id, except_session_uuid=current_session_uuid)
    )
    return SuccessEnvelope(statusCode=200, data=RevokeOtherSessionsResponse(revoked_count=result.revoked_count))


@router.delete(
    "/me/{uuid}",
    response_model=SuccessEnvelope[RevokeSessionResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Session belongs to another user"},
        404: {"model": ErrorEnvelope, "description": "Session not found"},
        409: {"model": ErrorEnvelope, "description": "Session already revoked"},
    },
    summary="Sign out one of my devices",
)
async def revoke_my_session(
    uuid: str,
    current_user: User = Depends(require_authenticated_user),
    use_case: RevokeSessionUseCase = Depends(get_revoke_session_use_case),
):
    assert current_user.id is not None
    try:
        await use_case.execute(RevokeSessionCommand(uuid=uuid, requester_user_id=current_user.id))
    except (SessionNotFoundError, NotSessionOwnerError, SessionAlreadyRevokedError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=RevokeSessionResponse(message="Session revoked."))


@router.get(
    "",
    dependencies=[Depends(require_permission("session:list"))],
    response_model=SuccessEnvelope[SessionListResponse],
    summary="List sessions (admin)",
)
async def list_sessions(
    user_id: int | None = Query(default=None, description="Filter by internal user id."),
    include_revoked: bool = Query(default=False),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListSessionsUseCase = Depends(get_list_sessions_use_case),
):
    result = await use_case.execute(
        ListSessionsQuery(
            user_id=user_id, include_revoked=include_revoked, pagination=PaginationParams(offset=offset, limit=limit)
        )
    )
    return SuccessEnvelope(
        statusCode=200,
        data=SessionListResponse(
            items=[SessionResponse.from_entity(s, include_admin_fields=True) for s in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.get(
    "/{uuid}",
    dependencies=[Depends(require_permission("session:read"))],
    response_model=SuccessEnvelope[SessionResponse],
    responses={404: {"model": ErrorEnvelope, "description": "Session not found"}},
    summary="Get a session (admin)",
)
async def get_session(uuid: str, use_case: GetSessionUseCase = Depends(get_get_session_use_case)):
    try:
        result = await use_case.execute(GetSessionByUuidQuery(uuid=uuid))
    except SessionNotFoundError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=SessionResponse.from_entity(result.session, include_admin_fields=True))


@router.delete(
    "/{uuid}",
    response_model=SuccessEnvelope[RevokeSessionResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Session not found"},
        409: {"model": ErrorEnvelope, "description": "Session already revoked"},
    },
    summary="Revoke any session (admin)",
)
async def admin_revoke_session(
    uuid: str,
    current_user: User = Depends(require_permission("session:revoke")),
    use_case: RevokeSessionUseCase = Depends(get_revoke_session_use_case),
):
    assert current_user.id is not None
    try:
        await use_case.execute(RevokeSessionCommand(uuid=uuid, requester_user_id=current_user.id, allow_any=True))
    except (SessionNotFoundError, SessionAlreadyRevokedError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=RevokeSessionResponse(message="Session revoked."))
