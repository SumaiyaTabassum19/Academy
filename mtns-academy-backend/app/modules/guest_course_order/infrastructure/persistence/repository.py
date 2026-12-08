from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.guest_course_order.infrastructure.persistence.models import (
    GuestCourseOrderModel,
)


class SQLAlchemyGuestCourseOrderRepository:
    """Persistence operations for guest course checkout orders."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, order: GuestCourseOrderModel
    ) -> GuestCourseOrderModel:
        self.session.add(order)
        await self.session.flush()
        await self.session.refresh(order)
        return order

    async def update(
        self, order: GuestCourseOrderModel
    ) -> GuestCourseOrderModel:
        saved = await self.session.merge(order)
        await self.session.flush()
        await self.session.refresh(saved)
        return saved

    async def get_by_id(self, order_id: int) -> GuestCourseOrderModel | None:
        return await self.session.get(GuestCourseOrderModel, order_id)

    async def get_by_uuid(
        self, order_uuid: UUID | str
    ) -> GuestCourseOrderModel | None:
        normalized_uuid = (
            order_uuid if isinstance(order_uuid, UUID) else UUID(str(order_uuid))
        )
        stmt = select(GuestCourseOrderModel).where(
            GuestCourseOrderModel.uuid == normalized_uuid
        )
        return await self.session.scalar(stmt)

    async def get_by_uuid_for_update(
        self, order_uuid: UUID | str
    ) -> GuestCourseOrderModel | None:
        normalized_uuid = (
            order_uuid if isinstance(order_uuid, UUID) else UUID(str(order_uuid))
        )
        stmt = (
            select(GuestCourseOrderModel)
            .where(GuestCourseOrderModel.uuid == normalized_uuid)
            .with_for_update()
        )
        return await self.session.scalar(stmt)

    async def get_by_idempotency_key(
        self, idempotency_key: str
    ) -> GuestCourseOrderModel | None:
        stmt = select(GuestCourseOrderModel).where(
            GuestCourseOrderModel.idempotency_key == idempotency_key
        )
        return await self.session.scalar(stmt)

    async def get_by_idempotency_key_for_update(
        self, idempotency_key: str
    ) -> GuestCourseOrderModel | None:
        stmt = (
            select(GuestCourseOrderModel)
            .where(GuestCourseOrderModel.idempotency_key == idempotency_key)
            .with_for_update()
        )
        return await self.session.scalar(stmt)
