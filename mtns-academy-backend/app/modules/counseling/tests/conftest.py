from collections.abc import Callable
from datetime import datetime

import pytest
import uuid_utils

from app.core.event_bus import InMemoryEventBus
from app.core.pagination import PaginationParams
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot, SlotStatus
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository


class InMemoryCounselingSlotRepository(ICounselingSlotRepository):
    def __init__(self) -> None:
        self.store: dict[int, CounselingSlot] = {}
        self._next_id = 1

    def _find_by(self, predicate: Callable[[CounselingSlot], bool]) -> CounselingSlot | None:
        for slot in self.store.values():
            if predicate(slot):
                return slot
        return None

    async def get_by_id(self, slot_id: int) -> CounselingSlot | None:
        return self.store.get(slot_id)

    async def get_by_uuid(self, uuid: str) -> CounselingSlot | None:
        return self._find_by(lambda s: s.uuid == uuid)

    async def create(self, slot: CounselingSlot) -> CounselingSlot:
        slot.id = self._next_id
        self._next_id += 1
        slot.uuid = str(uuid_utils.uuid7())
        self.store[slot.id] = slot
        return slot

    async def update(self, slot: CounselingSlot) -> CounselingSlot:
        assert slot.id is not None
        self.store[slot.id] = slot
        return slot

    async def list_all(
        self,
        instructor_id: int | None = None,
        status: SlotStatus | None = None,
        start_from: datetime | None = None,
        start_to: datetime | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CounselingSlot], int]:
        items = list(self.store.values())
        if instructor_id is not None:
            items = [s for s in items if s.instructor_id == instructor_id]
        if status is not None:
            items = [s for s in items if s.status == status]
        if start_from is not None:
            items = [s for s in items if s.start_time >= start_from]
        if start_to is not None:
            items = [s for s in items if s.start_time <= start_to]
        total = len(items)
        return items[pagination.offset : pagination.offset + pagination.limit], total

    async def list_overlapping(
        self, instructor_id: int, start_time: datetime, end_time: datetime
    ) -> list[CounselingSlot]:
        return [
            s
            for s in self.store.values()
            if s.instructor_id == instructor_id
            and s.status != SlotStatus.CANCELLED
            and s.start_time < end_time
            and s.end_time > start_time
        ]


class InMemoryCounselingBookingRepository(ICounselingBookingRepository):
    def __init__(self, slot_repo: InMemoryCounselingSlotRepository | None = None) -> None:
        self.store: dict[int, CounselingBooking] = {}
        self._next_id = 1
        self._slot_repo = slot_repo

    def _find_by(self, predicate: Callable[[CounselingBooking], bool]) -> CounselingBooking | None:
        for booking in self.store.values():
            if predicate(booking):
                return booking
        return None

    async def get_by_id(self, booking_id: int) -> CounselingBooking | None:
        return self.store.get(booking_id)

    async def get_by_uuid(self, uuid: str) -> CounselingBooking | None:
        return self._find_by(lambda b: b.uuid == uuid)

    async def create(self, booking: CounselingBooking) -> CounselingBooking:
        booking.id = self._next_id
        self._next_id += 1
        booking.uuid = str(uuid_utils.uuid7())
        self.store[booking.id] = booking
        return booking

    async def update(self, booking: CounselingBooking) -> CounselingBooking:
        assert booking.id is not None
        self.store[booking.id] = booking
        return booking

    async def get_active_by_slot(self, slot_id: int) -> CounselingBooking | None:
        return self._find_by(
            lambda b: b.slot_id == slot_id and b.status in (BookingStatus.PENDING, BookingStatus.APPROVED)
        )

    async def list_all(
        self,
        slot_id: int | None = None,
        student_id: int | None = None,
        instructor_id: int | None = None,
        status: BookingStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CounselingBooking], int]:
        items = list(self.store.values())
        if slot_id is not None:
            items = [b for b in items if b.slot_id == slot_id]
        if student_id is not None:
            items = [b for b in items if b.student_id == student_id]
        if status is not None:
            items = [b for b in items if b.status == status]
        if instructor_id is not None:
            assert self._slot_repo is not None
            items = [
                b
                for b in items
                if (slot := self._slot_repo.store.get(b.slot_id)) is not None and slot.instructor_id == instructor_id
            ]
        total = len(items)
        return items[pagination.offset : pagination.offset + pagination.limit], total


@pytest.fixture
def slot_repo() -> InMemoryCounselingSlotRepository:
    return InMemoryCounselingSlotRepository()


@pytest.fixture
def booking_repo(slot_repo: InMemoryCounselingSlotRepository) -> InMemoryCounselingBookingRepository:
    return InMemoryCounselingBookingRepository(slot_repo=slot_repo)


@pytest.fixture
def event_bus() -> InMemoryEventBus:
    return InMemoryEventBus()
