from app.core.event_bus import IEventBus
from app.modules.counseling.cqrs.command import CancelSlotCommand
from app.modules.counseling.cqrs.result import CancelSlotResult
from app.modules.counseling.domain.events import CounselingBookingCancelledEvent, CounselingSlotCancelledEvent
from app.modules.counseling.domain.exceptions import NotSlotOwnerError, SlotNotFoundError
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository


class CancelSlotUseCase:
    def __init__(
        self, slot_repo: ICounselingSlotRepository, booking_repo: ICounselingBookingRepository, event_bus: IEventBus
    ) -> None:
        self.slot_repo = slot_repo
        self.booking_repo = booking_repo
        self.event_bus = event_bus

    async def execute(self, command: CancelSlotCommand) -> CancelSlotResult:
        slot = await self.slot_repo.get_by_uuid(command.uuid)
        if not slot:
            raise SlotNotFoundError(f"Slot with uuid '{command.uuid}' not found.")

        if not (command.is_superuser or command.is_admin) and slot.instructor_id != command.current_user_id:
            raise NotSlotOwnerError("Only the owning instructor, an admin, or a superuser may cancel this slot.")

        assert slot.id is not None
        active_booking = await self.booking_repo.get_active_by_slot(slot.id)
        if active_booking is not None:
            active_booking.cancel()
            await self.booking_repo.update(active_booking)
            await self.event_bus.publish(
                CounselingBookingCancelledEvent(
                    booking_uuid=active_booking.uuid or "",
                    slot_uuid=slot.uuid or "",
                    student_id=active_booking.student_id,
                )
            )

        slot.cancel()
        updated = await self.slot_repo.update(slot)

        await self.event_bus.publish(
            CounselingSlotCancelledEvent(slot_uuid=updated.uuid or "", instructor_id=updated.instructor_id)
        )

        return CancelSlotResult(slot=updated)
