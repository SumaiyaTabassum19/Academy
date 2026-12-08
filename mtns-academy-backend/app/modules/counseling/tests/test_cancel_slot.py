from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.command import CancelSlotCommand
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot, SlotStatus
from app.modules.counseling.domain.exceptions import (
    InvalidSlotStatusTransitionError,
    NotSlotOwnerError,
    SlotNotFoundError,
)
from app.modules.counseling.use_cases.cancel_slot import CancelSlotUseCase


def _future(hours: int) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


@pytest.mark.asyncio
async def test_cancel_slot_success_by_owner(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))

    use_case = CancelSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    result = await use_case.execute(CancelSlotCommand(uuid=slot.uuid, current_user_id=1, is_superuser=False))

    assert result.slot.status == SlotStatus.CANCELLED


@pytest.mark.asyncio
async def test_cancel_slot_by_superuser(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))

    use_case = CancelSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    result = await use_case.execute(CancelSlotCommand(uuid=slot.uuid, current_user_id=999, is_superuser=True))

    assert result.slot.status == SlotStatus.CANCELLED


@pytest.mark.asyncio
async def test_cancel_slot_not_owner_raises_error(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))

    use_case = CancelSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    with pytest.raises(NotSlotOwnerError):
        await use_case.execute(CancelSlotCommand(uuid=slot.uuid, current_user_id=2, is_superuser=False))


@pytest.mark.asyncio
async def test_cancel_slot_not_found_raises_error(slot_repo, booking_repo, event_bus) -> None:
    use_case = CancelSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    with pytest.raises(SlotNotFoundError):
        await use_case.execute(CancelSlotCommand(uuid="nonexistent", current_user_id=1, is_superuser=False))


@pytest.mark.asyncio
async def test_cancel_already_cancelled_slot_raises_error(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2), status=SlotStatus.CANCELLED)
    )

    use_case = CancelSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    with pytest.raises(InvalidSlotStatusTransitionError):
        await use_case.execute(CancelSlotCommand(uuid=slot.uuid, current_user_id=1, is_superuser=False))


@pytest.mark.asyncio
async def test_cancel_slot_also_cancels_active_booking(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2), status=SlotStatus.PENDING)
    )
    assert slot.id is not None
    booking = await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=5))

    use_case = CancelSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    await use_case.execute(CancelSlotCommand(uuid=slot.uuid, current_user_id=1, is_superuser=False))

    assert booking.id is not None
    updated_booking = await booking_repo.get_by_id(booking.id)
    assert updated_booking is not None
    assert updated_booking.status == BookingStatus.CANCELLED
