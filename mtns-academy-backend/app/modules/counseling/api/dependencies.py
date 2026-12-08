from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.event_bus import IEventBus
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository
from app.modules.counseling.infrastructure.persistence.repository import (
    SQLAlchemyCounselingBookingRepository,
    SQLAlchemyCounselingSlotRepository,
)
from app.modules.counseling.use_cases.apply_to_slot import ApplyToSlotUseCase
from app.modules.counseling.use_cases.approve_booking import ApproveBookingUseCase
from app.modules.counseling.use_cases.cancel_booking import CancelBookingUseCase
from app.modules.counseling.use_cases.cancel_slot import CancelSlotUseCase
from app.modules.counseling.use_cases.create_slot import CreateSlotUseCase
from app.modules.counseling.use_cases.get_slot import GetSlotUseCase
from app.modules.counseling.use_cases.list_bookings import ListBookingsUseCase
from app.modules.counseling.use_cases.list_own_bookings import ListOwnBookingsUseCase
from app.modules.counseling.use_cases.list_slots import ListSlotsUseCase
from app.modules.counseling.use_cases.reject_booking import RejectBookingUseCase
from app.modules.payment.api.dependencies import get_payment_repo, get_refund_use_case
from app.modules.payment.domain.interfaces import IPaymentRepository
from app.modules.payment.use_cases.refund_payment import RefundPaymentUseCase


def get_event_bus(request: Request) -> IEventBus:
    return request.app.state.event_bus


async def get_slot_repo(db: AsyncSession = Depends(get_db)) -> ICounselingSlotRepository:
    return SQLAlchemyCounselingSlotRepository(db)


async def get_booking_repo(db: AsyncSession = Depends(get_db)) -> ICounselingBookingRepository:
    return SQLAlchemyCounselingBookingRepository(db)


async def get_create_slot_use_case(
    slot_repo: ICounselingSlotRepository = Depends(get_slot_repo), event_bus: IEventBus = Depends(get_event_bus)
) -> CreateSlotUseCase:
    return CreateSlotUseCase(slot_repo=slot_repo, event_bus=event_bus)


async def get_list_slots_use_case(slot_repo: ICounselingSlotRepository = Depends(get_slot_repo)) -> ListSlotsUseCase:
    return ListSlotsUseCase(slot_repo=slot_repo)


async def get_get_slot_use_case(slot_repo: ICounselingSlotRepository = Depends(get_slot_repo)) -> GetSlotUseCase:
    return GetSlotUseCase(slot_repo=slot_repo)


async def get_cancel_slot_use_case(
    slot_repo: ICounselingSlotRepository = Depends(get_slot_repo),
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
    event_bus: IEventBus = Depends(get_event_bus),
) -> CancelSlotUseCase:
    return CancelSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)


async def get_apply_to_slot_use_case(
    slot_repo: ICounselingSlotRepository = Depends(get_slot_repo),
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
    event_bus: IEventBus = Depends(get_event_bus),
) -> ApplyToSlotUseCase:
    return ApplyToSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)


async def get_list_bookings_use_case(
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
) -> ListBookingsUseCase:
    return ListBookingsUseCase(booking_repo=booking_repo)


async def get_list_own_bookings_use_case(
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
) -> ListOwnBookingsUseCase:
    return ListOwnBookingsUseCase(booking_repo=booking_repo)


async def get_approve_booking_use_case(
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
    slot_repo: ICounselingSlotRepository = Depends(get_slot_repo),
    event_bus: IEventBus = Depends(get_event_bus),
) -> ApproveBookingUseCase:
    return ApproveBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)


async def get_reject_booking_use_case(
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
    slot_repo: ICounselingSlotRepository = Depends(get_slot_repo),
    event_bus: IEventBus = Depends(get_event_bus),
    payment_repo: IPaymentRepository = Depends(get_payment_repo),
    refund_use_case: RefundPaymentUseCase = Depends(get_refund_use_case),
) -> RejectBookingUseCase:
    return RejectBookingUseCase(
        booking_repo=booking_repo,
        slot_repo=slot_repo,
        event_bus=event_bus,
        payment_repo=payment_repo,
        refund_use_case=refund_use_case,
    )


async def get_cancel_booking_use_case(
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
    slot_repo: ICounselingSlotRepository = Depends(get_slot_repo),
    event_bus: IEventBus = Depends(get_event_bus),
) -> CancelBookingUseCase:
    return CancelBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
