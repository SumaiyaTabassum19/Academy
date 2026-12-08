from app.modules.counseling.cqrs.query import GetSlotByUuidQuery
from app.modules.counseling.cqrs.result import GetSlotResult
from app.modules.counseling.domain.exceptions import SlotNotFoundError
from app.modules.counseling.domain.interfaces import ICounselingSlotRepository


class GetSlotUseCase:
    def __init__(self, slot_repo: ICounselingSlotRepository) -> None:
        self.slot_repo = slot_repo

    async def execute(self, query: GetSlotByUuidQuery) -> GetSlotResult:
        slot = await self.slot_repo.get_by_uuid(query.uuid)
        if not slot:
            raise SlotNotFoundError(f"Slot with uuid '{query.uuid}' not found.")
        return GetSlotResult(slot=slot)
