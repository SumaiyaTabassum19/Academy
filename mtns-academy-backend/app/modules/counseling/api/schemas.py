from datetime import datetime
from decimal import Decimal

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PaginatedResponse
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot, SlotStatus


class CreateSlotRequest(BaseModel):
    start_time: datetime = Field(description="Start of the counseling slot.")
    end_time: datetime = Field(description="End of the counseling slot.")
    package_id: int | None = Field(default=None, description="Admin-created counseling package.")
    session_mode: str = Field(default="online", description="online or offline")
    meeting_url: str | None = Field(default=None, max_length=500)
    venue_address: str | None = Field(default=None, max_length=500)
    payment_flow: Literal["approval_first", "payment_first"] = "approval_first"


class CounselingSlotUpdateRequest(BaseModel):
    start_time: datetime | None = None
    end_time: datetime | None = None
    package_id: int | None = Field(default=None, gt=0)
    session_mode: Literal["online", "offline"] | None = None
    meeting_url: str | None = Field(default=None, max_length=500)
    venue_address: str | None = Field(default=None, max_length=500)
    payment_flow: Literal["approval_first", "payment_first"] | None = None


class SlotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    instructor_id: int
    instructor_name: str | None = None
    instructor_profile_slug: str | None = None
    start_time: datetime
    end_time: datetime
    status: SlotStatus
    is_booked: bool = False
    package_id: int | None = None
    package_name: str | None = None
    duration_minutes: int | None = None
    price: Decimal | None = None
    currency: str | None = None
    session_mode: str = "online"
    meeting_url: str | None = None
    venue_address: str | None = None
    payment_flow: str = "approval_first"
    created_at: datetime | None
    updated_at: datetime | None

    @classmethod
    def from_entity(cls, slot: CounselingSlot) -> SlotResponse:
        return cls(
            uuid=slot.uuid or "",
            instructor_id=slot.instructor_id,
            start_time=slot.start_time,
            end_time=slot.end_time,
            status=slot.status,
            package_id=slot.package_id,
            package_name=slot.package_name,
            duration_minutes=slot.duration_minutes,
            price=slot.price,
            currency=slot.currency,
            session_mode=slot.session_mode,
            meeting_url=slot.meeting_url,
            venue_address=slot.venue_address,
            payment_flow=slot.payment_flow,
            created_at=slot.created_at,
            updated_at=slot.updated_at,
        )


SlotListResponse = PaginatedResponse[SlotResponse]


class CounselingPackageCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = None
    duration_minutes: int = Field(gt=0)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="BDT", min_length=3, max_length=3)


class CounselingPackageUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = None
    duration_minutes: int | None = Field(default=None, gt=0)
    price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    is_active: bool | None = None


class CounselingPackageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    name: str
    description: str | None
    duration_minutes: int
    price: Decimal
    currency: str
    is_active: bool
    created_by: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ApplyToSlotRequest(BaseModel):
    slot_uuid: str = Field(description="UUID of the counseling slot to apply for.")


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    slot_id: int
    student_id: int
    student_name: str | None = None
    package_name: str | None = None
    instructor_name: str | None = None
    instructor_profile_slug: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    duration_minutes: int | None = None
    session_mode: str | None = None
    price: Decimal | None = None
    currency: str | None = None
    status: BookingStatus
    payment_flow: str = "approval_first"
    payment_status: str = "unpaid"
    created_at: datetime | None
    updated_at: datetime | None

    @classmethod
    def from_entity(cls, booking: CounselingBooking) -> BookingResponse:
        return cls(
            uuid=str(booking.uuid or ""),
            slot_id=booking.slot_id,
            student_id=booking.student_id,
            status=booking.status,
            payment_flow=booking.payment_flow,
            payment_status=booking.payment_status,
            created_at=booking.created_at,
            updated_at=booking.updated_at,
        )



class BookingDetailResponse(BookingResponse):
    meeting_url: str | None = None
    venue_address: str | None = None
    payment_provider: str | None = None
    payment_amount: Decimal | None = None
    payment_currency: str | None = None
    payment_transaction_id: str | None = None
    payment_reference: str | None = None
    payment_gateway_status: str | None = None
    payment_paid_at: datetime | None = None
    payment_created_at: datetime | None = None


BookingListResponse = PaginatedResponse[BookingResponse]


class CounselingBookingMessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=5000)


class CounselingBookingMessageResponse(BaseModel):
    uuid: str
    booking_uuid: str
    sender_user_id: int
    sender_role: str
    body: str
    created_at: datetime
