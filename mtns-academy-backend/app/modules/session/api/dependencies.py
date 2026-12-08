from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import ICacheService
from app.core.database import get_db
from app.core.event_bus import IEventBus
from app.modules.auth.api.dependencies import get_cache_service
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.session.infrastructure.persistence.repository import SQLAlchemySessionRepository
from app.modules.session.use_cases.get_session import GetSessionUseCase
from app.modules.session.use_cases.list_my_sessions import ListMySessionsUseCase
from app.modules.session.use_cases.list_sessions import ListSessionsUseCase
from app.modules.session.use_cases.revoke_other_sessions import RevokeOtherSessionsUseCase
from app.modules.session.use_cases.revoke_session import RevokeSessionUseCase


def get_event_bus(request: Request) -> IEventBus:
    return request.app.state.event_bus


async def get_session_repo(db: AsyncSession = Depends(get_db)) -> ISessionRepository:
    return SQLAlchemySessionRepository(db)


async def get_list_my_sessions_use_case(
    session_repo: ISessionRepository = Depends(get_session_repo),
) -> ListMySessionsUseCase:
    return ListMySessionsUseCase(session_repo=session_repo)


async def get_list_sessions_use_case(
    session_repo: ISessionRepository = Depends(get_session_repo),
) -> ListSessionsUseCase:
    return ListSessionsUseCase(session_repo=session_repo)


async def get_get_session_use_case(session_repo: ISessionRepository = Depends(get_session_repo)) -> GetSessionUseCase:
    return GetSessionUseCase(session_repo=session_repo)


async def get_revoke_session_use_case(
    session_repo: ISessionRepository = Depends(get_session_repo),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
) -> RevokeSessionUseCase:
    return RevokeSessionUseCase(session_repo=session_repo, cache=cache, event_bus=event_bus)


async def get_revoke_other_sessions_use_case(
    session_repo: ISessionRepository = Depends(get_session_repo),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
) -> RevokeOtherSessionsUseCase:
    return RevokeOtherSessionsUseCase(session_repo=session_repo, cache=cache, event_bus=event_bus)
