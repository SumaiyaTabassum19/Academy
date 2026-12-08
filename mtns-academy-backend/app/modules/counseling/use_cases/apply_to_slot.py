from app.core.event_bus import IEventBus
from app.modules.counseling.cqrs.command import ApplyToSlotCommand
from app.modules.counseling.cqrs.result import ApplyToSlotResult
from app.modules.counseling.domain.entities import CounselingBooking, SlotStatus
from app.modules.counseling.domain.events import CounselingBookingRequestedEvent
from app.modules.counseling.domain.exceptions import (
    SelfBookingNotAllowedError,
    SlotNotAvailableError,
    SlotNotFoundError,
)
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository


class ApplyToSlotUseCase:
    def __init__(
        self, slot_repo: ICounselingSlotRepository, booking_repo: ICounselingBookingRepository, event_bus: IEventBus
    ) -> None:
        self.slot_repo = slot_repo
        self.booking_repo = booking_repo
        self.event_bus = event_bus

    async def execute(self, command: ApplyToSlotCommand) -> ApplyToSlotResult:
        slot = await self.slot_repo.get_by_uuid_for_update(command.slot_uuid)
        if not slot:
            raise SlotNotFoundError(f"Slot with uuid '{command.slot_uuid}' not found.")

        if slot.status != SlotStatus.OPEN:
            raise SlotNotAvailableError("Slot is not open for booking.")

        if slot.instructor_id == command.student_id:
            raise SelfBookingNotAllowedError("Cannot book your own counseling slot.")

        assert slot.id is not None
        existing_active = await self.booking_repo.get_active_by_slot(slot.id)
        if existing_active is not None:
            raise SlotNotAvailableError("Slot already has an active booking.")

        booking = CounselingBooking(
            slot_id=slot.id,
            student_id=command.student_id,
            payment_flow=slot.payment_flow,
            payment_status=(
                "not_required"
                if slot.price is None or slot.price <= 0
                else "unpaid"
            ),
        )
        saved_booking = await self.booking_repo.create(booking)

        slot.hold()
        updated_slot = await self.slot_repo.update(slot)

        await self.event_bus.publish(
            CounselingBookingRequestedEvent(
                booking_uuid=saved_booking.uuid or "",
                slot_uuid=updated_slot.uuid or "",
                student_id=saved_booking.student_id,
                instructor_id=updated_slot.instructor_id,
            )
        )

        return ApplyToSlotResult(booking=saved_booking)
