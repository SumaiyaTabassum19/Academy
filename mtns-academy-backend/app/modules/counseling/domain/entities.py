from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from app.modules.counseling.domain.exceptions import (
    InvalidBookingStatusTransitionError,
    InvalidSlotStatusTransitionError,
)


class SlotStatus(StrEnum):
    OPEN = "open"
    PENDING = "pending"
    BOOKED = "booked"
    CANCELLED = "cancelled"


@dataclass
class CounselingSlot:
    instructor_id: int
    start_time: datetime
    end_time: datetime
    id: int | None = None
    uuid: str | None = None
    status: SlotStatus = SlotStatus.OPEN
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None
    package_id: int | None = None
    package_name: str | None = None
    duration_minutes: int | None = None
    price: Decimal | None = None
    currency: str | None = None
    session_mode: str = "online"
    meeting_url: str | None = None
    venue_address: str | None = None
    payment_flow: str = "approval_first"

    def hold(self) -> None:
        if self.status != SlotStatus.OPEN:
            raise InvalidSlotStatusTransitionError("Slot must be open to be held.")
        self.status = SlotStatus.PENDING

    def confirm(self) -> None:
        if self.status != SlotStatus.PENDING:
            raise InvalidSlotStatusTransitionError("Slot must be pending to be confirmed.")
        self.status = SlotStatus.BOOKED

    def release(self) -> None:
        if self.status not in (SlotStatus.PENDING, SlotStatus.BOOKED):
            raise InvalidSlotStatusTransitionError("Slot must be pending or booked to be released.")
        self.status = SlotStatus.OPEN

    def cancel(self) -> None:
        if self.status == SlotStatus.CANCELLED:
            raise InvalidSlotStatusTransitionError("Slot is already cancelled.")
        self.status = SlotStatus.CANCELLED


class BookingStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


@dataclass
class CounselingBooking:
    slot_id: int
    student_id: int
    id: int | None = None
    uuid: str | None = None
    status: BookingStatus = BookingStatus.PENDING
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None
    payment_flow: str = "approval_first"
    payment_status: str = "unpaid"

    def approve(self) -> None:
        if self.status != BookingStatus.PENDING:
            raise InvalidBookingStatusTransitionError("Booking must be pending to be approved.")
        self.status = BookingStatus.APPROVED

    def reject(self) -> None:
        if self.status != BookingStatus.PENDING:
            raise InvalidBookingStatusTransitionError("Booking must be pending to be rejected.")
        self.status = BookingStatus.REJECTED

    def cancel(self) -> None:
        if self.status not in (BookingStatus.PENDING, BookingStatus.APPROVED):
            raise InvalidBookingStatusTransitionError("Booking must be pending or approved to be cancelled.")
        self.status = BookingStatus.CANCELLED
