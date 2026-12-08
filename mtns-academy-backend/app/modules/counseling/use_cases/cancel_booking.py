from app.core.event_bus import IEventBus
from app.modules.counseling.cqrs.command import CancelBookingCommand
from app.modules.counseling.cqrs.result import CancelBookingResult
from app.modules.counseling.domain.events import CounselingBookingCancelledEvent
from app.modules.counseling.domain.exceptions import BookingNotFoundError, NotBookingOwnerError, SlotNotFoundError
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository


class CancelBookingUseCase:
    def __init__(
        self, booking_repo: ICounselingBookingRepository, slot_repo: ICounselingSlotRepository, event_bus: IEventBus
    ) -> None:
        self.booking_repo = booking_repo
        self.slot_repo = slot_repo
        self.event_bus = event_bus

    async def execute(self, command: CancelBookingCommand) -> CancelBookingResult:
        booking = await self.booking_repo.get_by_uuid(command.uuid)
        if not booking:
            raise BookingNotFoundError(f"Booking with uuid '{command.uuid}' not found.")

        if booking.student_id != command.current_user_id:
            raise NotBookingOwnerError("Only the owning student may cancel this booking.")

        slot = await self.slot_repo.get_by_id(booking.slot_id)
        if not slot:
            raise SlotNotFoundError(f"Slot with id '{booking.slot_id}' not found.")

        booking.cancel()
        slot.release()

        updated_booking = await self.booking_repo.update(booking)
        await self.slot_repo.update(slot)

        await self.event_bus.publish(
            CounselingBookingCancelledEvent(
                booking_uuid=updated_booking.uuid or "",
                slot_uuid=slot.uuid or "",
                student_id=updated_booking.student_id,
            )
        )

        return CancelBookingResult(booking=updated_booking)
