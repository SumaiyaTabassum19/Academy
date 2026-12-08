from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.event_bus import IEventBus
from app.modules.announcement.domain.interfaces import IAnnouncementRepository
from app.modules.announcement.infrastructure.persistence.repository import SQLAlchemyAnnouncementRepository
from app.modules.announcement.use_cases.create_announcement import CreateAnnouncementUseCase
from app.modules.announcement.use_cases.delete_announcement import DeleteAnnouncementUseCase
from app.modules.announcement.use_cases.get_announcement import GetAnnouncementUseCase
from app.modules.announcement.use_cases.list_announcements import ListAnnouncementsUseCase
from app.modules.announcement.use_cases.publish_announcement import PublishAnnouncementUseCase
from app.modules.announcement.use_cases.update_announcement import UpdateAnnouncementUseCase


def get_event_bus(request: Request) -> IEventBus:
    return request.app.state.event_bus


async def get_announcement_repo(db: AsyncSession = Depends(get_db)) -> IAnnouncementRepository:
    return SQLAlchemyAnnouncementRepository(db)


async def get_create_announcement_use_case(
    repo: IAnnouncementRepository = Depends(get_announcement_repo), event_bus: IEventBus = Depends(get_event_bus)
) -> CreateAnnouncementUseCase:
    return CreateAnnouncementUseCase(repo=repo, event_bus=event_bus)


async def get_update_announcement_use_case(
    repo: IAnnouncementRepository = Depends(get_announcement_repo), event_bus: IEventBus = Depends(get_event_bus)
) -> UpdateAnnouncementUseCase:
    return UpdateAnnouncementUseCase(repo=repo, event_bus=event_bus)


async def get_publish_announcement_use_case(
    repo: IAnnouncementRepository = Depends(get_announcement_repo), event_bus: IEventBus = Depends(get_event_bus)
) -> PublishAnnouncementUseCase:
    return PublishAnnouncementUseCase(repo=repo, event_bus=event_bus)


async def get_delete_announcement_use_case(
    repo: IAnnouncementRepository = Depends(get_announcement_repo),
) -> DeleteAnnouncementUseCase:
    return DeleteAnnouncementUseCase(repo=repo)


async def get_get_announcement_use_case(
    repo: IAnnouncementRepository = Depends(get_announcement_repo),
) -> GetAnnouncementUseCase:
    return GetAnnouncementUseCase(repo=repo)


async def get_list_announcements_use_case(
    repo: IAnnouncementRepository = Depends(get_announcement_repo),
) -> ListAnnouncementsUseCase:
    return ListAnnouncementsUseCase(repo=repo)
