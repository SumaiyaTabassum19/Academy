from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.command import RejectBookingCommand
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot, SlotStatus
from app.modules.counseling.domain.exceptions import (
    BookingNotFoundError,
    InvalidBookingStatusTransitionError,
    NotSlotOwnerError,
)
from app.modules.counseling.use_cases.reject_booking import RejectBookingUseCase


def _future(hours: int) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


async def _pending_booking(slot_repo, booking_repo, instructor_id: int = 1, student_id: int = 2):
    slot = await slot_repo.create(
        CounselingSlot(
            instructor_id=instructor_id, start_time=_future(1), end_time=_future(2), status=SlotStatus.PENDING
        )
    )
    booking = await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=student_id))
    return slot, booking


@pytest.mark.asyncio
async def test_reject_booking_success(slot_repo, booking_repo, event_bus) -> None:
    slot, booking = await _pending_booking(slot_repo, booking_repo)

    use_case = RejectBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    result = await use_case.execute(RejectBookingCommand(uuid=booking.uuid, current_user_id=1, is_superuser=False))

    assert result.booking.status == BookingStatus.REJECTED
    updated_slot = await slot_repo.get_by_id(slot.id)
    assert updated_slot.status == SlotStatus.OPEN


@pytest.mark.asyncio
async def test_reject_booking_not_owner_raises_error(slot_repo, booking_repo, event_bus) -> None:
    _, booking = await _pending_booking(slot_repo, booking_repo)

    use_case = RejectBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    with pytest.raises(NotSlotOwnerError):
        await use_case.execute(RejectBookingCommand(uuid=booking.uuid, current_user_id=2, is_superuser=False))


@pytest.mark.asyncio
async def test_reject_nonexistent_booking_raises_error(slot_repo, booking_repo, event_bus) -> None:
    use_case = RejectBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    with pytest.raises(BookingNotFoundError):
        await use_case.execute(RejectBookingCommand(uuid="nonexistent", current_user_id=1, is_superuser=False))


@pytest.mark.asyncio
async def test_reject_non_pending_booking_raises_error(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2), status=SlotStatus.BOOKED)
    )
    booking = await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=2, status=BookingStatus.APPROVED))

    use_case = RejectBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    with pytest.raises(InvalidBookingStatusTransitionError):
        await use_case.execute(RejectBookingCommand(uuid=booking.uuid, current_user_id=1, is_superuser=False))
