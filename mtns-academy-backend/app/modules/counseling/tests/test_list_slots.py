from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.query import ListSlotsQuery
from app.modules.counseling.domain.entities import CounselingSlot, SlotStatus
from app.modules.counseling.use_cases.list_slots import ListSlotsUseCase


def _future(hours: int) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


@pytest.mark.asyncio
async def test_list_slots_filters_by_instructor(slot_repo) -> None:
    await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))
    await slot_repo.create(CounselingSlot(instructor_id=2, start_time=_future(1), end_time=_future(2)))

    use_case = ListSlotsUseCase(slot_repo=slot_repo)
    result = await use_case.execute(ListSlotsQuery(instructor_id=1))

    assert result.page.total == 1
    assert result.page.items[0].instructor_id == 1


@pytest.mark.asyncio
async def test_list_slots_filters_by_status(slot_repo) -> None:
    open_slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))
    cancelled_slot = await slot_repo.create(
        CounselingSlot(instructor_id=1, start_time=_future(3), end_time=_future(4), status=SlotStatus.CANCELLED)
    )

    use_case = ListSlotsUseCase(slot_repo=slot_repo)
    result = await use_case.execute(ListSlotsQuery(status=SlotStatus.CANCELLED.value))

    assert result.page.total == 1
    assert result.page.items[0].id == cancelled_slot.id
    assert open_slot.status == SlotStatus.OPEN
