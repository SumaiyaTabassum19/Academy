from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.command import CreateSlotCommand
from app.modules.counseling.domain.entities import SlotStatus
from app.modules.counseling.domain.exceptions import InvalidSlotTimeError, SlotOverlapError
from app.modules.counseling.use_cases.create_slot import CreateSlotUseCase


def _future(hours: int) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


@pytest.mark.asyncio
async def test_create_slot_success(slot_repo, event_bus) -> None:
    use_case = CreateSlotUseCase(slot_repo=slot_repo, event_bus=event_bus)
    result = await use_case.execute(CreateSlotCommand(instructor_id=1, start_time=_future(1), end_time=_future(2)))

    assert result.slot.uuid is not None
    assert result.slot.instructor_id == 1
    assert result.slot.status == SlotStatus.OPEN


@pytest.mark.asyncio
async def test_create_slot_end_before_start_raises_error(slot_repo, event_bus) -> None:
    use_case = CreateSlotUseCase(slot_repo=slot_repo, event_bus=event_bus)
    with pytest.raises(InvalidSlotTimeError):
        await use_case.execute(CreateSlotCommand(instructor_id=1, start_time=_future(2), end_time=_future(1)))


@pytest.mark.asyncio
async def test_create_slot_in_the_past_raises_error(slot_repo, event_bus) -> None:
    use_case = CreateSlotUseCase(slot_repo=slot_repo, event_bus=event_bus)
    with pytest.raises(InvalidSlotTimeError):
        await use_case.execute(
            CreateSlotCommand(instructor_id=1, start_time=datetime.now(UTC) - timedelta(hours=1), end_time=_future(1))
        )


@pytest.mark.asyncio
async def test_create_slot_overlap_raises_error(slot_repo, event_bus) -> None:
    use_case = CreateSlotUseCase(slot_repo=slot_repo, event_bus=event_bus)
    await use_case.execute(CreateSlotCommand(instructor_id=1, start_time=_future(1), end_time=_future(3)))

    with pytest.raises(SlotOverlapError):
        await use_case.execute(CreateSlotCommand(instructor_id=1, start_time=_future(2), end_time=_future(4)))


@pytest.mark.asyncio
async def test_create_slot_no_overlap_across_instructors(slot_repo, event_bus) -> None:
    use_case = CreateSlotUseCase(slot_repo=slot_repo, event_bus=event_bus)
    await use_case.execute(CreateSlotCommand(instructor_id=1, start_time=_future(1), end_time=_future(3)))

    result = await use_case.execute(CreateSlotCommand(instructor_id=2, start_time=_future(1), end_time=_future(3)))
    assert result.slot.instructor_id == 2
