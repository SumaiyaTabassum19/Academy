from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PaginationParams
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot, SlotStatus
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository
from app.modules.counseling.infrastructure.persistence.mapper import (
    map_booking_to_domain,
    map_booking_to_persistence,
    map_slot_to_domain,
    map_slot_to_persistence,
)
from app.modules.counseling.infrastructure.persistence.models import CounselingBookingModel, CounselingSlotModel

_ACTIVE_BOOKING_STATUSES = (BookingStatus.PENDING.value, BookingStatus.APPROVED.value)


class SQLAlchemyCounselingSlotRepository(ICounselingSlotRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, slot_id: int) -> CounselingSlot | None:
        orm = await self.session.get(CounselingSlotModel, slot_id)
        return map_slot_to_domain(orm) if orm else None

    async def get_by_uuid(self, uuid: str) -> CounselingSlot | None:
        stmt = select(CounselingSlotModel).where(CounselingSlotModel.uuid == uuid)
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_slot_to_domain(orm) if orm else None

    async def get_by_uuid_for_update(self, uuid: str) -> CounselingSlot | None:
        stmt = (
            select(CounselingSlotModel)
            .where(CounselingSlotModel.uuid == uuid)
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_slot_to_domain(orm) if orm else None

    async def create(self, slot: CounselingSlot) -> CounselingSlot:
        orm = map_slot_to_persistence(slot)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_slot_to_domain(orm)

    async def update(self, slot: CounselingSlot) -> CounselingSlot:
        orm = map_slot_to_persistence(slot)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_slot_to_domain(merged)

    async def list_all(
        self,
        instructor_id: int | None = None,
        status: SlotStatus | None = None,
        start_from: datetime | None = None,
        start_to: datetime | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CounselingSlot], int]:
        base = select(CounselingSlotModel)

        if instructor_id is not None:
            base = base.where(CounselingSlotModel.instructor_id == instructor_id)
        if status is not None:
            base = base.where(CounselingSlotModel.status == status.value)
        if start_from is not None:
            base = base.where(CounselingSlotModel.start_time >= start_from)
        if start_to is not None:
            base = base.where(CounselingSlotModel.start_time <= start_to)

        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = base.order_by(CounselingSlotModel.start_time.asc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        orm_list = result.scalars().all()

        return [map_slot_to_domain(s) for s in orm_list], total

    async def list_overlapping(
        self, instructor_id: int, start_time: datetime, end_time: datetime
    ) -> list[CounselingSlot]:
        stmt = select(CounselingSlotModel).where(
            CounselingSlotModel.instructor_id == instructor_id,
            CounselingSlotModel.status != SlotStatus.CANCELLED.value,
            CounselingSlotModel.start_time < end_time,
            CounselingSlotModel.end_time > start_time,
        )
        result = await self.session.execute(stmt)
        orm_list = result.scalars().all()
        return [map_slot_to_domain(s) for s in orm_list]


class SQLAlchemyCounselingBookingRepository(ICounselingBookingRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, booking_id: int) -> CounselingBooking | None:
        orm = await self.session.get(CounselingBookingModel, booking_id)
        return map_booking_to_domain(orm) if orm else None

    async def get_by_uuid(self, uuid: str) -> CounselingBooking | None:
        stmt = select(CounselingBookingModel).where(CounselingBookingModel.uuid == uuid)
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_booking_to_domain(orm) if orm else None

    async def create(self, booking: CounselingBooking) -> CounselingBooking:
        orm = map_booking_to_persistence(booking)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_booking_to_domain(orm)

    async def update(self, booking: CounselingBooking) -> CounselingBooking:
        orm = map_booking_to_persistence(booking)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_booking_to_domain(merged)

    async def get_active_by_slot(self, slot_id: int) -> CounselingBooking | None:
        stmt = select(CounselingBookingModel).where(
            CounselingBookingModel.slot_id == slot_id, CounselingBookingModel.status.in_(_ACTIVE_BOOKING_STATUSES)
        )
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_booking_to_domain(orm) if orm else None

    async def list_all(
        self,
        slot_id: int | None = None,
        student_id: int | None = None,
        instructor_id: int | None = None,
        status: BookingStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CounselingBooking], int]:
        base = select(CounselingBookingModel)

        if instructor_id is not None:
            base = base.join(CounselingSlotModel, CounselingBookingModel.slot_id == CounselingSlotModel.id).where(
                CounselingSlotModel.instructor_id == instructor_id
            )
        if slot_id is not None:
            base = base.where(CounselingBookingModel.slot_id == slot_id)
        if student_id is not None:
            base = base.where(CounselingBookingModel.student_id == student_id)
        if status is not None:
            base = base.where(CounselingBookingModel.status == status.value)

        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = base.order_by(CounselingBookingModel.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        orm_list = result.scalars().all()

        return [map_booking_to_domain(b) for b in orm_list], total
