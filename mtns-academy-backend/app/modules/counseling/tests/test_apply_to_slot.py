from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.command import ApplyToSlotCommand
from app.modules.counseling.domain.entities import BookingStatus, CounselingSlot, SlotStatus
from app.modules.counseling.domain.exceptions import (
    SelfBookingNotAllowedError,
    SlotNotAvailableError,
    SlotNotFoundError,
)
from app.modules.counseling.use_cases.apply_to_slot import ApplyToSlotUseCase


def _future(hours: int) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


@pytest.mark.asyncio
async def test_apply_to_slot_success(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))

    use_case = ApplyToSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    result = await use_case.execute(ApplyToSlotCommand(slot_uuid=slot.uuid, student_id=2))

    assert result.booking.status == BookingStatus.PENDING
    assert result.booking.student_id == 2

    updated_slot = await slot_repo.get_by_id(slot.id)
    assert updated_slot.status == SlotStatus.PENDING


@pytest.mark.asyncio
async def test_apply_to_nonexistent_slot_raises_error(slot_repo, booking_repo, event_bus) -> None:
    use_case = ApplyToSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    with pytest.raises(SlotNotFoundError):
        await use_case.execute(ApplyToSlotCommand(slot_uuid="nonexistent", student_id=2))


@pytest.mark.asyncio
async def test_apply_to_non_open_slot_raises_error(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2), status=SlotStatus.BOOKED)
    )

    use_case = ApplyToSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    with pytest.raises(SlotNotAvailableError):
        await use_case.execute(ApplyToSlotCommand(slot_uuid=slot.uuid, student_id=2))


@pytest.mark.asyncio
async def test_apply_to_own_slot_raises_error(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))

    use_case = ApplyToSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    with pytest.raises(SelfBookingNotAllowedError):
        await use_case.execute(ApplyToSlotCommand(slot_uuid=slot.uuid, student_id=1))


@pytest.mark.asyncio
async def test_apply_to_slot_with_existing_active_booking_raises_error(slot_repo, booking_repo, event_bus) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))

    use_case = ApplyToSlotUseCase(slot_repo=slot_repo, booking_repo=booking_repo, event_bus=event_bus)
    await use_case.execute(ApplyToSlotCommand(slot_uuid=slot.uuid, student_id=2))

    # Manually reopen the slot to isolate the "existing active booking" guard from the OPEN guard.
    reopened = await slot_repo.get_by_id(slot.id)
    reopened.status = SlotStatus.OPEN
    await slot_repo.update(reopened)

    with pytest.raises(SlotNotAvailableError):
        await use_case.execute(ApplyToSlotCommand(slot_uuid=slot.uuid, student_id=3))
