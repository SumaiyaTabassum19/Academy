from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class CounselingSlotCreatedEvent:
    slot_uuid: str
    instructor_id: int
    start_time: datetime
    end_time: datetime


@dataclass(frozen=True)
class CounselingSlotCancelledEvent:
    slot_uuid: str
    instructor_id: int


@dataclass(frozen=True)
class CounselingBookingRequestedEvent:
    booking_uuid: str
    slot_uuid: str
    student_id: int
    instructor_id: int


@dataclass(frozen=True)
class CounselingBookingApprovedEvent:
    booking_uuid: str
    slot_uuid: str
    student_id: int
    instructor_id: int


@dataclass(frozen=True)
class CounselingBookingRejectedEvent:
    booking_uuid: str
    slot_uuid: str
    student_id: int
    instructor_id: int


@dataclass(frozen=True)
class CounselingBookingCancelledEvent:
    booking_uuid: str
    slot_uuid: str
    student_id: int
