from datetime import UTC, datetime, timedelta

import pytest

from app.modules.counseling.cqrs.query import ListOwnBookingsQuery
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot
from app.modules.counseling.use_cases.list_own_bookings import ListOwnBookingsUseCase


def _future(hours: int) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


@pytest.mark.asyncio
async def test_list_own_bookings_returns_only_caller_bookings(slot_repo, booking_repo) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))
    await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=10))
    await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=11))

    use_case = ListOwnBookingsUseCase(booking_repo=booking_repo)
    result = await use_case.execute(ListOwnBookingsQuery(student_id=10))

    assert result.page.total == 1
    assert result.page.items[0].student_id == 10


@pytest.mark.asyncio
async def test_list_own_bookings_filters_by_status(slot_repo, booking_repo) -> None:
    slot = await slot_repo.create(CounselingSlot(instructor_id=1, start_time=_future(1), end_time=_future(2)))
    await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=10, status=BookingStatus.CANCELLED))
    await booking_repo.create(CounselingBooking(slot_id=slot.id, student_id=10, status=BookingStatus.PENDING))

    use_case = ListOwnBookingsUseCase(booking_repo=booking_repo)
    result = await use_case.execute(ListOwnBookingsQuery(student_id=10, status=BookingStatus.PENDING.value))

    assert result.page.total == 1
    assert result.page.items[0].status == BookingStatus.PENDING
