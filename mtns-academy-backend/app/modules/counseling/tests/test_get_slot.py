from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.query import GetSlotByUuidQuery
from app.modules.counseling.domain.entities import CounselingSlot
from app.modules.counseling.domain.exceptions import SlotNotFoundError
from app.modules.counseling.use_cases.get_slot import GetSlotUseCase


@pytest.mark.asyncio
async def test_get_slot_success(slot_repo) -> None:
    slot = await slot_repo.create(
        CounselingSlot(
            instructor_id=1,
            start_time=datetime.now(UTC) + timedelta(hours=1),
            end_time=datetime.now(UTC) + timedelta(hours=2),
        )
    )

    use_case = GetSlotUseCase(slot_repo=slot_repo)
    result = await use_case.execute(GetSlotByUuidQuery(uuid=slot.uuid))

    assert result.slot.id == slot.id


@pytest.mark.asyncio
async def test_get_slot_not_found_raises_error(slot_repo) -> None:
    use_case = GetSlotUseCase(slot_repo=slot_repo)
    with pytest.raises(SlotNotFoundError):
        await use_case.execute(GetSlotByUuidQuery(uuid="nonexistent"))
