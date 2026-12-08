from dataclasses import dataclass

from app.core.pagination import Page
from app.modules.counseling.domain.entities import CounselingBooking, CounselingSlot


@dataclass(frozen=True)
class CreateSlotResult:
    slot: CounselingSlot


@dataclass(frozen=True)
class CancelSlotResult:
    slot: CounselingSlot


@dataclass(frozen=True)
class GetSlotResult:
    slot: CounselingSlot


@dataclass(frozen=True)
class ListSlotsResult:
    page: Page[CounselingSlot]


@dataclass(frozen=True)
class ApplyToSlotResult:
    booking: CounselingBooking


@dataclass(frozen=True)
class ApproveBookingResult:
    booking: CounselingBooking


@dataclass(frozen=True)
class RejectBookingResult:
    booking: CounselingBooking


@dataclass(frozen=True)
class CancelBookingResult:
    booking: CounselingBooking


@dataclass(frozen=True)
class GetBookingResult:
    booking: CounselingBooking


@dataclass(frozen=True)
class ListBookingsResult:
    page: Page[CounselingBooking]
