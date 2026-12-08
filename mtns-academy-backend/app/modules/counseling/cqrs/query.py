from dataclasses import dataclass, field
from datetime import datetime

from app.core.pagination import PaginationParams


@dataclass(frozen=True)
class GetSlotByUuidQuery:
    uuid: str


@dataclass(frozen=True)
class ListSlotsQuery:
    instructor_id: int | None = None
    status: str | None = None
    start_from: datetime | None = None
    start_to: datetime | None = None
    pagination: PaginationParams = field(default_factory=PaginationParams)


@dataclass(frozen=True)
class GetBookingByUuidQuery:
    uuid: str


@dataclass(frozen=True)
class ListBookingsQuery:
    slot_id: int | None = None
    student_id: int | None = None
    instructor_id: int | None = None
    status: str | None = None
    pagination: PaginationParams = field(default_factory=PaginationParams)


@dataclass(frozen=True)
class ListOwnBookingsQuery:
    student_id: int
    status: str | None = None
    pagination: PaginationParams = field(default_factory=PaginationParams)
