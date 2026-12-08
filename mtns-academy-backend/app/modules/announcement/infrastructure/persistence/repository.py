from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from app.core.pagination import PaginationParams
from app.modules.announcement.domain.entities import Announcement, AnnouncementScope, AnnouncementStatus
from app.modules.announcement.domain.interfaces import IAnnouncementRepository
from app.modules.announcement.infrastructure.persistence.mapper import map_to_domain, map_to_persistence
from app.modules.announcement.infrastructure.persistence.models import AnnouncementModel


class SQLAlchemyAnnouncementRepository(IAnnouncementRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_uuid(self, uuid: str) -> Announcement | None:
        stmt = select(AnnouncementModel).where(AnnouncementModel.uuid == uuid)
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_to_domain(orm) if orm else None

    async def create(self, announcement: Announcement) -> Announcement:
        orm = map_to_persistence(announcement)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_to_domain(orm)

    async def update(self, announcement: Announcement) -> Announcement:
        assert announcement.id is not None
        orm = await self.session.get(AnnouncementModel, announcement.id)
        if orm is None:
            return announcement

        orm.title = announcement.title
        orm.body = announcement.body
        orm.scope = announcement.scope.value
        orm.course_id = announcement.course_id
        orm.announcer_id = announcement.announcer_id
        orm.status = announcement.status.value
        orm.published_at = announcement.published_at

        await self.session.flush()
        await self.session.refresh(orm)
        return map_to_domain(orm)

    async def delete(self, uuid: str) -> None:
        stmt = select(AnnouncementModel).where(AnnouncementModel.uuid == uuid)
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        if orm:
            await self.session.delete(orm)
            await self.session.flush()

    async def list_all(
        self,
        scope: AnnouncementScope | None = None,
        status: AnnouncementStatus | None = None,
        course_id: int | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Announcement], int]:
        base = select(AnnouncementModel)

        if scope is not None:
            base = base.where(AnnouncementModel.scope == scope.value)
        if status is not None:
            base = base.where(AnnouncementModel.status == status.value)
        if course_id is not None:
            base = base.where(AnnouncementModel.course_id == course_id)

        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = base.order_by(AnnouncementModel.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        orm_list = result.scalars().all()

        return [map_to_domain(a) for a in orm_list], total

    async def list_visible_to(
        self,
        scopes: tuple[AnnouncementScope, ...],
        course_ids: tuple[int, ...],
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Announcement], int]:
        # Only published rows, and a course announcement only for a course the
        # reader is actually enrolled in.
        visibility: list[ColumnElement[bool]] = [
            AnnouncementModel.scope.in_([s.value for s in scopes if s is not AnnouncementScope.COURSE_ONLY])
        ]
        if course_ids and AnnouncementScope.COURSE_ONLY in scopes:
            visibility.append(
                (AnnouncementModel.scope == AnnouncementScope.COURSE_ONLY.value)
                & AnnouncementModel.course_id.in_(course_ids)
            )

        base = (
            select(AnnouncementModel)
            .where(AnnouncementModel.status == AnnouncementStatus.PUBLISHED.value)
            .where(AnnouncementModel.deleted_at.is_(None))
            .where(or_(*visibility))
        )

        total_result = await self.session.execute(select(func.count()).select_from(base.subquery()))
        total = total_result.scalar_one()

        stmt = base.order_by(AnnouncementModel.published_at.desc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        return [map_to_domain(a) for a in result.scalars().all()], total
