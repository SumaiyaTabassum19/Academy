from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.query import ListBookingsQuery
from app.modules.counseling.domain.entities import CounselingBooking, CounselingSlot
from app.modules.counseling.use_cases.list_bookings import ListBookingsUseCase


def _future(hours: int) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


@pytest.mark.asyncio
async def test_list_bookings_filters_by_instructor(slot_repo, booking_repo) -> None:
    slot_a = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))
    slot_b = await slot_repo.create(CounselingSlot(instructor_id=2, start_time=_future(1), end_time=_future(2)))
    await booking_repo.create(CounselingBooking(slot_id=slot_a.id, student_id=10))
    await booking_repo.create(CounselingBooking(slot_id=slot_b.id, student_id=11))

    use_case = ListBookingsUseCase(booking_repo=booking_repo)
    result = await use_case.execute(ListBookingsQuery(instructor_id=1))

    assert result.page.total == 1
    assert result.page.items[0].slot_id == slot_a.id


@pytest.mark.asyncio
async def test_list_bookings_filters_by_student(slot_repo, booking_repo) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))
    await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=10))
    await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=11))

    use_case = ListBookingsUseCase(booking_repo=booking_repo)
    result = await use_case.execute(ListBookingsQuery(student_id=11))

    assert result.page.total == 1
    assert result.page.items[0].student_id == 11
