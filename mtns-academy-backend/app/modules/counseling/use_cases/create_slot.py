from datetime import UTC, datetime

from app.core.event_bus import IEventBus
from app.modules.counseling.cqrs.command import CreateSlotCommand
from app.modules.counseling.cqrs.result import CreateSlotResult
from app.modules.counseling.domain.entities import CounselingSlot
from app.modules.counseling.domain.events import CounselingSlotCreatedEvent
from app.modules.counseling.domain.exceptions import InvalidSlotTimeError, SlotOverlapError
from app.modules.counseling.domain.interfaces import ICounselingSlotRepository


class CreateSlotUseCase:
    def __init__(self, slot_repo: ICounselingSlotRepository, event_bus: IEventBus) -> None:
        self.slot_repo = slot_repo
        self.event_bus = event_bus

    async def execute(self, command: CreateSlotCommand) -> CreateSlotResult:
        if command.end_time <= command.start_time:
            raise InvalidSlotTimeError("end_time must be after start_time.")

        if command.start_time <= datetime.now(UTC):
            raise InvalidSlotTimeError("start_time must be in the future.")

        overlapping = await self.slot_repo.list_overlapping(command.instructor_id, command.start_time, command.end_time)
        if overlapping:
            raise SlotOverlapError("Slot overlaps with an existing slot for this instructor.")

        slot = CounselingSlot(
            instructor_id=command.instructor_id,
            start_time=command.start_time,
            end_time=command.end_time,
            package_id=command.package_id,
            package_name=command.package_name,
            duration_minutes=command.duration_minutes,
            price=command.price,
            currency=command.currency,
            session_mode=command.session_mode,
            meeting_url=command.meeting_url,
            venue_address=command.venue_address,
            payment_flow=command.payment_flow,
        )
        saved = await self.slot_repo.create(slot)

        await self.event_bus.publish(
            CounselingSlotCreatedEvent(
                slot_uuid=saved.uuid or "",
                instructor_id=saved.instructor_id,
                start_time=saved.start_time,
                end_time=saved.end_time,
            )
        )

        return CreateSlotResult(slot=saved)
