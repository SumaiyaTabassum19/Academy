from abc import ABC, abstractmethod
from datetime import datetime

from app.core.pagination import PaginationParams
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot, SlotStatus


class ICounselingSlotRepository(ABC):
    @abstractmethod
    async def get_by_id(self, slot_id: int) -> CounselingSlot | None:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> CounselingSlot | None:
        pass

    async def get_by_uuid_for_update(self, uuid: str) -> CounselingSlot | None:
        """Load a slot for booking; repositories may override with FOR UPDATE."""
        return await self.get_by_uuid(uuid)

    @abstractmethod
    async def create(self, slot: CounselingSlot) -> CounselingSlot:
        pass

    @abstractmethod
    async def update(self, slot: CounselingSlot) -> CounselingSlot:
        pass

    @abstractmethod
    async def list_all(
        self,
        instructor_id: int | None = None,
        status: SlotStatus | None = None,
        start_from: datetime | None = None,
        start_to: datetime | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CounselingSlot], int]:
        pass

    @abstractmethod
    async def list_overlapping(
        self, instructor_id: int, start_time: datetime, end_time: datetime
    ) -> list[CounselingSlot]:
        """Return the instructor's non-cancelled slots overlapping [start_time, end_time)."""


class ICounselingBookingRepository(ABC):
    @abstractmethod
    async def get_by_id(self, booking_id: int) -> CounselingBooking | None:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> CounselingBooking | None:
        pass

    @abstractmethod
    async def create(self, booking: CounselingBooking) -> CounselingBooking:
        pass

    @abstractmethod
    async def update(self, booking: CounselingBooking) -> CounselingBooking:
        pass

    @abstractmethod
    async def get_active_by_slot(self, slot_id: int) -> CounselingBooking | None:
        """Return the slot's PENDING or APPROVED booking, if any."""

    @abstractmethod
    async def list_all(
        self,
        slot_id: int | None = None,
        student_id: int | None = None,
        instructor_id: int | None = None,
        status: BookingStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CounselingBooking], int]:
        """List bookings; ``instructor_id`` filters via a join to the booking's slot."""
