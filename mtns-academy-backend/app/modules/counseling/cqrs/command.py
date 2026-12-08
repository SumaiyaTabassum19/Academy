from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class CreateSlotCommand:
    instructor_id: int
    start_time: datetime
    end_time: datetime
    package_id: int | None = None
    package_name: str | None = None
    duration_minutes: int | None = None
    price: Decimal | None = None
    currency: str | None = None
    session_mode: str = "online"
    meeting_url: str | None = None
    venue_address: str | None = None
    payment_flow: str = "approval_first"


@dataclass(frozen=True)
class CancelSlotCommand:
    uuid: str
    current_user_id: int
    is_superuser: bool
    is_admin: bool = False


@dataclass(frozen=True)
class ApplyToSlotCommand:
    slot_uuid: str
    student_id: int


@dataclass(frozen=True)
class ApproveBookingCommand:
    uuid: str
    current_user_id: int
    is_superuser: bool


@dataclass(frozen=True)
class RejectBookingCommand:
    uuid: str
    current_user_id: int
    is_superuser: bool


@dataclass(frozen=True)
class CancelBookingCommand:
    uuid: str
    current_user_id: int
