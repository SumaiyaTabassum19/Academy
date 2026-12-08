from app.core.event_bus import IEventBus
from app.modules.counseling.cqrs.command import ApproveBookingCommand
from app.modules.counseling.cqrs.result import ApproveBookingResult
from app.modules.counseling.domain.events import CounselingBookingApprovedEvent
from app.modules.counseling.domain.exceptions import BookingNotFoundError, InvalidBookingStatusTransitionError, NotSlotOwnerError, SlotNotFoundError
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository


class ApproveBookingUseCase:
    def __init__(
        self, booking_repo: ICounselingBookingRepository, slot_repo: ICounselingSlotRepository, event_bus: IEventBus
    ) -> None:
        self.booking_repo = booking_repo
        self.slot_repo = slot_repo
        self.event_bus = event_bus

    async def execute(self, command: ApproveBookingCommand) -> ApproveBookingResult:
        booking = await self.booking_repo.get_by_uuid(command.uuid)
        if not booking:
            raise BookingNotFoundError(f"Booking with uuid '{command.uuid}' not found.")

        slot = await self.slot_repo.get_by_id(booking.slot_id)
        if not slot:
            raise SlotNotFoundError(f"Slot with id '{booking.slot_id}' not found.")

        if not command.is_superuser and slot.instructor_id != command.current_user_id:
            raise NotSlotOwnerError("Only the owning instructor or a superuser may approve this booking.")

        if booking.payment_flow == "payment_first" and booking.payment_status not in ("paid", "not_required"):
            raise InvalidBookingStatusTransitionError(
                "Payment must be completed before approving this booking."
            )
        booking.approve()
        slot.confirm()

        updated_booking = await self.booking_repo.update(booking)
        updated_slot = await self.slot_repo.update(slot)

        await self.event_bus.publish(
            CounselingBookingApprovedEvent(
                booking_uuid=updated_booking.uuid or "",
                slot_uuid=updated_slot.uuid or "",
                student_id=updated_booking.student_id,
                instructor_id=updated_slot.instructor_id,
            )
        )

        return ApproveBookingResult(booking=updated_booking)


