from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.announcement.infrastructure.persistence.repository import SQLAlchemyAnnouncementRepository
from app.modules.course_enrollment.infrastructure.persistence.repository import SQLAlchemyCourseEnrollmentRepository
from app.modules.notification.domain.interfaces import INotificationRepository
from app.modules.notification.infrastructure.persistence.repository import SQLAlchemyNotificationRepository
from app.modules.notification.use_cases.dispatch import NotificationDispatcher
from app.modules.notification.use_cases.feed import GetFeedUseCase
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.infrastructure.persistence.repository import SQLAlchemyUserRepository


async def get_notification_repo(db: AsyncSession = Depends(get_db)) -> INotificationRepository:
    return SQLAlchemyNotificationRepository(db)


async def get_user_repo(db: AsyncSession = Depends(get_db)) -> IUserRepository:
    return SQLAlchemyUserRepository(db)


async def get_dispatcher(
    repo: INotificationRepository = Depends(get_notification_repo), user_repo: IUserRepository = Depends(get_user_repo)
) -> NotificationDispatcher:
    return NotificationDispatcher(repo=repo, user_repo=user_repo)


async def get_feed_use_case(
    repo: INotificationRepository = Depends(get_notification_repo), db: AsyncSession = Depends(get_db)
) -> GetFeedUseCase:
    return GetFeedUseCase(
        notification_repo=repo,
        announcement_repo=SQLAlchemyAnnouncementRepository(db),
        enrollment_repo=SQLAlchemyCourseEnrollmentRepository(db),
    )
