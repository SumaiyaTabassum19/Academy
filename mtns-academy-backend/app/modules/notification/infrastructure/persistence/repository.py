from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PaginationParams
from app.modules.notification.domain.entities import Notification, NotificationStatus
from app.modules.notification.domain.interfaces import INotificationRepository
from app.modules.notification.infrastructure.persistence.mapper import map_to_domain, map_to_persistence
from app.modules.notification.infrastructure.persistence.models import NotificationModel


class SQLAlchemyNotificationRepository(INotificationRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, notification: Notification) -> Notification | None:
        orm = map_to_persistence(notification)
        savepoint = await self.session.begin_nested()
        try:
            self.session.add(orm)
            await self.session.flush()
        except IntegrityError:
            # Duplicate dedupe key: this message is already queued.
            await savepoint.rollback()
            return None
        await self.session.refresh(orm)
        return map_to_domain(orm)

    async def update(self, notification: Notification) -> Notification:
        orm = map_to_persistence(notification)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_to_domain(merged)

    async def get_by_uuid(self, uuid: str) -> Notification | None:
        stmt = select(NotificationModel).where(NotificationModel.uuid == uuid)
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_to_domain(orm) if orm else None

    async def list_for_recipient(
        self, recipient_id: int, unread_only: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[Notification], int]:
        base = select(NotificationModel).where(
            NotificationModel.recipient_id == recipient_id, NotificationModel.deleted_at.is_(None)
        )
        if unread_only:
            base = base.where(NotificationModel.status != NotificationStatus.READ.value)

        total = (await self.session.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        stmt = base.order_by(NotificationModel.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_to_domain(r) for r in rows], total

    async def unread_count(self, recipient_id: int) -> int:
        stmt = select(func.count()).where(
            NotificationModel.recipient_id == recipient_id,
            NotificationModel.status != NotificationStatus.READ.value,
            NotificationModel.deleted_at.is_(None),
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def mark_all_read(self, recipient_id: int) -> int:
        stmt = (
            update(NotificationModel)
            .where(
                NotificationModel.recipient_id == recipient_id,
                NotificationModel.status != NotificationStatus.READ.value,
                NotificationModel.deleted_at.is_(None),
            )
            .values(status=NotificationStatus.READ.value, read_at=datetime.now(UTC))
        )
        result = await self.session.execute(stmt)
        # rowcount lives on CursorResult, which execute() returns for an UPDATE
        # but is not reflected in the declared Result type.
        return int(getattr(result, "rowcount", 0) or 0)

    async def list_pending(self, older_than: datetime, max_attempts: int, limit: int = 100) -> list[Notification]:
        stmt = (
            select(NotificationModel)
            .where(
                NotificationModel.status.in_((NotificationStatus.PENDING.value, NotificationStatus.FAILED.value)),
                NotificationModel.attempt_count < max_attempts,
                NotificationModel.created_at < older_than,
            )
            .order_by(NotificationModel.created_at.asc())
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_to_domain(r) for r in rows]
