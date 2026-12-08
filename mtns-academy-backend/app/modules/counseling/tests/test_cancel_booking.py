from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.command import CancelBookingCommand
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot, SlotStatus
from app.modules.counseling.domain.exceptions import (
    BookingNotFoundError,
    InvalidBookingStatusTransitionError,
    NotBookingOwnerError,
)
from app.modules.counseling.use_cases.cancel_booking import CancelBookingUseCase


def _future(hours: int) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


@pytest.mark.asyncio
async def test_cancel_pending_booking_success(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2), status=SlotStatus.PENDING)
    )
    booking = await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=2))

    use_case = CancelBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    result = await use_case.execute(CancelBookingCommand(uuid=booking.uuid, current_user_id=2))

    assert result.booking.status == BookingStatus.CANCELLED
    updated_slot = await slot_repo.get_by_id(slot.id)
    assert updated_slot.status == SlotStatus.OPEN


@pytest.mark.asyncio
async def test_cancel_approved_booking_success(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2), status=SlotStatus.BOOKED)
    )
    booking = await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=2, status=BookingStatus.APPROVED))

    use_case = CancelBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    result = await use_case.execute(CancelBookingCommand(uuid=booking.uuid, current_user_id=2))

    assert result.booking.status == BookingStatus.CANCELLED


@pytest.mark.asyncio
async def test_cancel_booking_not_owner_raises_error(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2), status=SlotStatus.PENDING)
    )
    booking = await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=2))

    use_case = CancelBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    with pytest.raises(NotBookingOwnerError):
        await use_case.execute(CancelBookingCommand(uuid=booking.uuid, current_user_id=3))


@pytest.mark.asyncio
async def test_cancel_nonexistent_booking_raises_error(slot_repo, booking_repo, event_bus) -> None:
    use_case = CancelBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    with pytest.raises(BookingNotFoundError):
        await use_case.execute(CancelBookingCommand(uuid="nonexistent", current_user_id=2))


@pytest.mark.asyncio
async def test_cancel_already_cancelled_booking_raises_error(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2), status=SlotStatus.OPEN)
    )
    booking = await booking_repo.create(
        CounselingBooking(slot_id=slot.id, student_id=2, status=BookingStatus.CANCELLED)
    )

    use_case = CancelBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
    with pytest.raises(InvalidBookingStatusTransitionError):
        await use_case.execute(CancelBookingCommand(uuid=booking.uuid, current_user_id=2))
